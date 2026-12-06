"""
High-level identity resolution API.

The IdentityResolver class provides a simple interface for resolving duplicate
records into unified golden records using General CRM tiered matching rules
and canonical UUID lifecycle management.

Example:
    >>> from c1v_id import IdentityResolver
    >>> resolver = IdentityResolver()
    >>> records = [
    ...     {"email": "john@gmail.com", "phone": "555-1234", "name": "John Doe"},
    ...     {"email": "johnd@gmail.com", "phone": "555-1234", "name": "Johnny Doe"},
    ... ]
    >>> golden = resolver.resolve(records)
    >>> len(golden)  # One unified record
    1
"""

import uuid
from dataclasses import dataclass
from typing import Any

import pandas as pd

from c1v_id.blocking import generate_pairs, make_blocks
from c1v_id.clustering import UnionFind
from c1v_id.config import ResolverConfig
from c1v_id.golden import build_golden_records
from c1v_id.normalize import (
    is_role_email,
    norm_address,
    norm_email,
    norm_name,
    norm_phone,
    norm_postal,
    norm_uuid,
)
from c1v_id.scoring import address_score, fuzzy_score

_HONORIFIC_PREFIXES: frozenset[str] = frozenset(
    {"mr", "mrs", "ms", "miss", "dr", "prof", "sir", "rev"}
)

_TIER_PRIORITY: dict[str | None, int] = {
    "tier_1a_uuid": 0,
    "tier_1b_contact": 1,
    "tier_2_quorum": 2,
}


def _clean_scalar(value: Any) -> str | None:
    """Safely convert a scalar cell to a stripped string, returning None for NA/empty."""
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, str):
        cleaned = value.strip()
        return cleaned or None
    try:
        if bool(pd.isna(value)):
            return None
    except (TypeError, ValueError):
        return None
    cleaned = str(value).strip()
    return cleaned or None


def _is_missing_id(value: Any) -> bool:
    """Return True if an input record ID cell is missing/NA/empty."""
    return _clean_scalar(value) is None


@dataclass
class MatchResult:
    """Result of matching two records.

    Attributes:
        score: Similarity score between 0.0 and 1.0
        decision: Classification ('auto_merge', 'needs_review', 'no_match')
        matched_on: List of fields that agreed on the pair
        field_scores: Individual scores per field
        tier: Rule tier that produced the decision
        reason: Machine-readable reason tag (e.g. 'possible_shared_household')
    """

    score: float
    decision: str
    matched_on: list[str]
    field_scores: dict[str, float]
    tier: str | None = None
    reason: str | None = None

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        return {
            "score": self.score,
            "decision": self.decision,
            "matched_on": self.matched_on,
            "field_scores": self.field_scores,
            "tier": self.tier,
            "reason": self.reason,
        }


class IdentityResolver:
    """Identity resolution engine.

    Resolves duplicate records into unified golden records using:
    - Blocking strategies for O(n) candidate generation
    - Neutral missing-field handling (no active-field weight renormalization)
    - General CRM tiered rules:
      - Tier 0: Hard vetoes (UUID clash, shared-household first-name clash)
      - Tier 1A: Deterministic entity UUID match
      - Tier 1B: Unique personal contact match (non-role email or phone, no conflict)
      - Tier 2: 3-of-5 quorum on {name, email, phone, address, postal}
      - Tier 3: Review band (2-of-5 quorum or single strong-key conflict)
      - Tier 4: No-match floor (<=1 weak signal; name alone never merges)
    - Contradiction-guarded transitive clustering
    - Canonical UUID lifecycle + configurable survivorship rules
    """

    def __init__(self, config: ResolverConfig | None = None) -> None:
        """Initialize resolver with optional configuration."""
        self.config = config or ResolverConfig()

    def match(self, record_a: dict[str, Any], record_b: dict[str, Any]) -> MatchResult:
        """Compare two records using General CRM tiered rules."""
        a = self._normalize_record(record_a)
        b = self._normalize_record(record_b)
        return self._match_normalized(a, b)

    def _match_normalized(
        self, a: dict[str, Any], b: dict[str, Any]
    ) -> MatchResult:
        """Score two already-normalized record dicts."""
        uuid_field = self.config.uuid_field
        weights = self.config.weights.normalized()
        thresholds = self.config.thresholds

        field_scores: dict[str, float] = {}
        matched_on: list[str] = []

        # 1. Entity UUID (Tier 1A / Tier 0)
        uuid_a = a.get(uuid_field)
        uuid_b = b.get(uuid_field)
        uuid_match = bool(uuid_a and uuid_b and uuid_a == uuid_b)
        uuid_conflict = bool(uuid_a and uuid_b and uuid_a != uuid_b)
        if uuid_a or uuid_b:
            field_scores[uuid_field] = 1.0 if uuid_match else 0.0

        # 2. Email (personal non-role exact match only; no fuzzy auto-merge)
        email_a = a.get("email")
        email_b = b.get("email")
        role_a = is_role_email(email_a, self.config.role_email_prefixes)
        role_b = is_role_email(email_b, self.config.role_email_prefixes)
        personal_email_a = None if role_a else email_a
        personal_email_b = None if role_b else email_b

        email_match = bool(
            personal_email_a and personal_email_b and personal_email_a == personal_email_b
        )
        email_conflict = bool(
            personal_email_a and personal_email_b and personal_email_a != personal_email_b
        )
        field_scores["email"] = 1.0 if email_match else 0.0
        if email_match:
            matched_on.append("email")

        # 3. Phone (exact match only)
        phone_a = a.get("phone")
        phone_b = b.get("phone")
        phone_match = bool(phone_a and phone_b and phone_a == phone_b)
        phone_conflict = bool(phone_a and phone_b and phone_a != phone_b)
        field_scores["phone"] = 1.0 if phone_match else 0.0
        if phone_match:
            matched_on.append("phone")

        # 4. Name (single combined signal for name or first+last)
        name_a, first_a, last_a = self._extract_name_parts(a)
        name_b, first_b, last_b = self._extract_name_parts(b)
        first_clash = self._has_first_name_clash(first_a, first_b)

        if name_a and name_b:
            name_score = fuzzy_score(name_a, name_b)
            last_ok = (
                last_a is None
                or last_b is None
                or fuzzy_score(last_a, last_b) >= self.config.name_threshold
            )
            name_match = (
                name_score >= self.config.name_threshold
                and last_ok
                and not first_clash
            )
            field_scores["name"] = name_score
            if name_match:
                matched_on.append("name")
        else:
            name_score = 0.0
            name_match = False
            field_scores["name"] = 0.0

        # 5. Address (token_sort_ratio + street-number veto; avoids WRatio false positives)
        addr_a = a.get("address")
        addr_b = b.get("address")
        if addr_a and addr_b:
            addr_score = address_score(addr_a, addr_b)
            address_match = addr_score >= self.config.address_threshold
            field_scores["address"] = addr_score
            if address_match:
                matched_on.append("address")
        else:
            address_match = False
            field_scores["address"] = 0.0

        # 6. Postal (normalized exact)
        postal_a = a.get("postal")
        postal_b = b.get("postal")
        postal_match = bool(postal_a and postal_b and postal_a == postal_b)
        field_scores["postal"] = 1.0 if postal_match else 0.0
        if postal_match:
            matched_on.append("postal")

        # Quorum & conflict summary across the 5 General CRM signals
        quorum_matches = sum(
            [name_match, email_match, phone_match, address_match, postal_match]
        )
        contact_or_location_match = (
            email_match or phone_match or address_match or postal_match
        )
        role_email_shared = bool(
            email_a and email_b and email_a == email_b and (role_a or role_b)
        )
        strong_key_conflict = email_conflict or phone_conflict
        both_strong_keys_conflict = email_conflict and phone_conflict

        review_mid = (
            thresholds.needs_review
            if thresholds.needs_review >= thresholds.auto_merge
            else round((thresholds.needs_review + thresholds.auto_merge) / 2, 4)
        )

        # Tier 0A: Conflicting entity UUIDs -> never auto_merge
        if uuid_conflict:
            if email_match or phone_match or quorum_matches >= self.config.review_min_matches:
                return self._build_result(
                    score=review_mid,
                    decision="needs_review",
                    matched_on=matched_on,
                    field_scores=field_scores,
                    tier="tier_0_veto",
                    reason="uuid_conflict",
                )
            return self._build_result(
                score=0.0,
                decision="no_match",
                matched_on=matched_on,
                field_scores=field_scores,
                tier="tier_0_veto",
                reason="uuid_conflict",
            )

        # Tier 1A: Exact entity UUID match -> deterministic auto_merge
        if uuid_match:
            matched_with_uuid = [uuid_field, *matched_on]
            return self._build_result(
                score=1.0,
                decision=thresholds.classify(1.0),
                matched_on=matched_with_uuid,
                field_scores=field_scores,
                tier="tier_1a_uuid",
                reason="uuid_match",
            )

        # Tier 0B: Shared household guard (contact/location match + clashing first names)
        if first_clash and (contact_or_location_match or role_email_shared):
            return self._build_result(
                score=review_mid,
                decision="needs_review",
                matched_on=matched_on,
                field_scores=field_scores,
                tier="tier_0_veto",
                reason="possible_shared_household",
            )

        # Tier 1B: Unique personal contact (email or phone) with no strong-key contradiction
        if (email_match or phone_match) and not strong_key_conflict:
            if (
                (email_match and phone_match)
                or self.config.weights.name == 0.0
                or not (name_a and name_b)
            ):
                score = 1.0
            else:
                # 0.95 base + up to 0.05 tie-breaker from name similarity
                score = 0.95 + 0.05 * name_score
            return self._build_result(
                score=score,
                decision=thresholds.classify(score),
                matched_on=matched_on,
                field_scores=field_scores,
                tier="tier_1b_contact",
                reason="contact_match",
            )

        # Tier 2: General CRM 3-of-5 quorum (unless both email and phone conflict)
        if (
            quorum_matches >= self.config.quorum_min_matches
            and not both_strong_keys_conflict
        ):
            quorum_score = min(
                1.0,
                max(
                    thresholds.auto_merge,
                    0.9 + 0.025 * (quorum_matches - self.config.quorum_min_matches),
                ),
            )
            return self._build_result(
                score=quorum_score,
                decision=thresholds.classify(quorum_score),
                matched_on=matched_on,
                field_scores=field_scores,
                tier="tier_2_quorum",
                reason=f"quorum_{quorum_matches}_of_5",
            )

        # Tier 3: Review band (2-of-5 quorum or Tier-1B blocked by strong-key conflict)
        if quorum_matches >= self.config.review_min_matches or (
            (email_match or phone_match) and strong_key_conflict
        ):
            reason = (
                "strong_key_conflict"
                if (email_match or phone_match) and strong_key_conflict
                else f"quorum_{quorum_matches}_of_5"
            )
            return self._build_result(
                score=review_mid,
                decision="needs_review",
                matched_on=matched_on,
                field_scores=field_scores,
                tier="tier_3_review",
                reason=reason,
            )

        # Tier 4: Floor (<=1 weak signal; neutral un-renormalized score strictly < needs_review)
        unrenormalized = (
            weights["email"] * field_scores["email"]
            + weights["phone"] * field_scores["phone"]
            + weights["name"] * field_scores["name"]
            + weights["address"] * field_scores["address"]
        )
        capped_score = min(max(thresholds.needs_review - 0.01, 0.0), unrenormalized)
        reason = (
            "role_email_ignored"
            if role_email_shared and quorum_matches == 0
            else "insufficient_evidence"
        )
        return self._build_result(
            score=capped_score,
            decision="no_match",
            matched_on=matched_on,
            field_scores=field_scores,
            tier="tier_4_no_match",
            reason=reason,
        )

    def _build_result(
        self,
        score: float,
        decision: str,
        matched_on: list[str],
        field_scores: dict[str, float],
        tier: str,
        reason: str,
    ) -> MatchResult:
        return MatchResult(
            score=round(score, 4),
            decision=decision,
            matched_on=matched_on,
            field_scores={k: round(v, 4) for k, v in field_scores.items()},
            tier=tier,
            reason=reason,
        )

    def resolve(
        self,
        records: list[dict[str, Any]] | pd.DataFrame,
        id_field: str = "id",
    ) -> pd.DataFrame:
        """Resolve a list of records into deduplicated golden records.

        Args:
            records: List of record dicts or a pandas DataFrame
            id_field: Name of the unique input record identifier field (default: 'id')

        Returns:
            DataFrame with golden records, each containing:
            - All survived field values
            - uuid (or config.uuid_field): Canonical entity UUID
            - cluster_id: Canonical entity UUID
            - source_count: Number of records merged
            - sources: List of source systems represented
            - source_ids: List of original record IDs (UUIDv4 auto-generated if missing)
        """
        if isinstance(records, list):
            if not records:
                return pd.DataFrame()
            df = pd.DataFrame(records)
        else:
            if records.empty:
                return pd.DataFrame()
            df = records.copy().reset_index(drop=True)

        # Ensure every input record has a stable ID (UUIDv4 when missing)
        if id_field not in df.columns:
            df[id_field] = [str(uuid.uuid4()) for _ in range(len(df))]
        else:
            df[id_field] = df[id_field].apply(
                lambda x: str(uuid.uuid4()) if _is_missing_id(x) else x
            )

        # Normalize all records
        df = self._normalize_dataframe(df)

        # Apply blocking to get candidate pairs
        try:
            block_df = make_blocks(
                df,
                self.config.blocking_strategies,
                uuid_field=self.config.uuid_field,
            )
        except (KeyError, ValueError):
            block_df = None

        pairs: set[tuple[int, int]] = set()
        if block_df is not None and not block_df.empty:
            for col in block_df.columns:
                temp_df = df.copy()
                temp_df["_block"] = block_df[col]
                col_pairs = generate_pairs(temp_df, "_block")
                pairs.update(col_pairs)

        pairs_list = sorted(pairs)

        if not pairs_list:
            clusters = {int(i): [int(i)] for i in df.index}
            return build_golden_records(
                df,
                clusters,
                self.config.survivorship_rules,
                self.config.source_priority,
                uuid_field=self.config.uuid_field,
            )

        # Pre-normalize each row dict once for fast, pandas-version-safe scoring & guards
        norm_records: dict[int, dict[str, Any]] = {
            int(idx): self._normalize_record(df.loc[idx].to_dict())
            for idx in df.index
        }

        # Score all candidate pairs and keep auto_merge candidates ordered by tier/score
        merge_candidates: list[tuple[int, float, int, int]] = []
        for idx_a, idx_b in pairs_list:
            result = self._match_normalized(norm_records[idx_a], norm_records[idx_b])
            if result.decision == "auto_merge":
                priority = _TIER_PRIORITY.get(result.tier, 99)
                merge_candidates.append((priority, -result.score, idx_a, idx_b))

        merge_candidates.sort()

        # Contradiction-guarded Union-Find clustering
        uf = UnionFind([int(i) for i in df.index])
        cluster_members: dict[int, list[int]] = {int(i): [int(i)] for i in df.index}

        for _priority, _neg_score, idx_a, idx_b in merge_candidates:
            root_a = uf.find(idx_a)
            root_b = uf.find(idx_b)
            if root_a == root_b:
                continue

            members_a = cluster_members[root_a]
            members_b = cluster_members[root_b]
            if not self._clusters_compatible(norm_records, members_a, members_b):
                continue

            uf.union(idx_a, idx_b)
            new_root = uf.find(idx_a)
            old_root = root_b if new_root == root_a else root_a
            cluster_members[new_root] = members_a + members_b
            del cluster_members[old_root]

        clusters = uf.get_clusters()

        return build_golden_records(
            df,
            clusters,
            self.config.survivorship_rules,
            self.config.source_priority,
            uuid_field=self.config.uuid_field,
        )

    def _clusters_compatible(
        self,
        norm_records: dict[int, dict[str, Any]],
        members_a: list[int],
        members_b: list[int],
    ) -> bool:
        """Reject cluster merges that violate Tier-0 or strong-key consistency."""
        uuid_field = self.config.uuid_field
        uuids_a = {
            norm_records[i][uuid_field]
            for i in members_a
            if norm_records[i].get(uuid_field)
        }
        uuids_b = {
            norm_records[i][uuid_field]
            for i in members_b
            if norm_records[i].get(uuid_field)
        }
        if len(uuids_a | uuids_b) > 1:
            return False

        for ia in members_a:
            ra = norm_records[ia]
            email_a = ra.get("email")
            personal_a = (
                None
                if is_role_email(email_a, self.config.role_email_prefixes)
                else email_a
            )
            phone_a = ra.get("phone")
            _, first_a, _ = self._extract_name_parts(ra)

            for ib in members_b:
                rb = norm_records[ib]
                # Exact matching entity UUID overrides lower-tier heuristics
                if (
                    ra.get(uuid_field)
                    and rb.get(uuid_field)
                    and ra[uuid_field] == rb[uuid_field]
                ):
                    continue

                email_b = rb.get("email")
                personal_b = (
                    None
                    if is_role_email(email_b, self.config.role_email_prefixes)
                    else email_b
                )
                phone_b = rb.get("phone")
                _, first_b, _ = self._extract_name_parts(rb)

                # Block merging two records whose personal email AND phone both disagree
                if (
                    personal_a
                    and personal_b
                    and personal_a != personal_b
                    and phone_a
                    and phone_b
                    and phone_a != phone_b
                ):
                    return False

                # Block merging two distinct first-name people (shared household guard)
                if self._has_first_name_clash(first_a, first_b):
                    return False

        return True

    def find_matches(
        self,
        record: dict[str, Any],
        candidates: list[dict[str, Any]] | pd.DataFrame,
        threshold: float | None = None,
    ) -> list[dict[str, Any]]:
        """Find all matching records for a given record."""
        if threshold is None:
            threshold = self.config.thresholds.needs_review

        if isinstance(candidates, pd.DataFrame):
            candidates_list = candidates.to_dict("records")
        else:
            candidates_list = candidates

        matches = []
        for candidate in candidates_list:
            result = self.match(record, candidate)
            if result.score >= threshold:
                matches.append({
                    "record": candidate,
                    "match": result.to_dict(),
                })

        matches.sort(key=lambda x: x["match"]["score"], reverse=True)
        return matches

    def _normalize_record(self, record: dict[str, Any]) -> dict[str, Any]:
        """Normalize a single record's fields safely across pandas 2.x and 3.x."""
        result = record.copy()
        uuid_field = self.config.uuid_field

        if uuid_field in result:
            result[uuid_field] = norm_uuid(result[uuid_field])

        if "email" in result:
            raw = _clean_scalar(result["email"])
            result["email"] = norm_email(raw) if raw else None

        if "phone" in result:
            raw = _clean_scalar(result["phone"])
            result["phone"] = norm_phone(raw) if raw else None

        if "name" in result:
            raw = _clean_scalar(result["name"])
            result["name"] = norm_name(raw) if raw else None

        if "first" in result:
            raw = _clean_scalar(result["first"])
            result["first"] = norm_name(raw) if raw else None

        if "last" in result:
            raw = _clean_scalar(result["last"])
            result["last"] = norm_name(raw) if raw else None

        if "address" in result:
            raw = _clean_scalar(result["address"])
            result["address"] = norm_address(raw) if raw else None

        if "postal" in result:
            raw = _clean_scalar(result["postal"])
            result["postal"] = norm_postal(raw) if raw else None

        return result

    def _normalize_dataframe(self, df: pd.DataFrame) -> pd.DataFrame:
        """Normalize all fields in a DataFrame."""
        result = df.copy()
        uuid_field = self.config.uuid_field

        if uuid_field in result.columns:
            result[uuid_field] = result[uuid_field].apply(norm_uuid)

        if "email" in result.columns:
            result["email"] = result["email"].apply(
                lambda x: norm_email(s) if (s := _clean_scalar(x)) else None
            )

        if "phone" in result.columns:
            result["phone"] = result["phone"].apply(
                lambda x: norm_phone(s) if (s := _clean_scalar(x)) else None
            )

        if "name" in result.columns:
            result["name"] = result["name"].apply(
                lambda x: norm_name(s) if (s := _clean_scalar(x)) else None
            )

        if "first" in result.columns:
            result["first"] = result["first"].apply(
                lambda x: norm_name(s) if (s := _clean_scalar(x)) else None
            )

        if "last" in result.columns:
            result["last"] = result["last"].apply(
                lambda x: norm_name(s) if (s := _clean_scalar(x)) else None
            )

        if "address" in result.columns:
            result["address"] = result["address"].apply(
                lambda x: norm_address(s) if (s := _clean_scalar(x)) else None
            )

        if "postal" in result.columns:
            result["postal"] = result["postal"].apply(
                lambda x: norm_postal(s) if (s := _clean_scalar(x)) else None
            )

        return result

    def _get_full_name(self, record: dict[str, Any]) -> str | None:
        """Extract full name from record (handles both 'name' and 'first'/'last')."""
        name = _clean_scalar(record.get("name"))
        if name:
            return name
        first = _clean_scalar(record.get("first"))
        last = _clean_scalar(record.get("last"))
        if first or last:
            parts = [p for p in (first, last) if p]
            return " ".join(parts).strip() or None
        return None

    def _extract_name_parts(
        self, record: dict[str, Any]
    ) -> tuple[str | None, str | None, str | None]:
        """Return (full_name, first_name, last_name) with leading honorifics stripped."""
        first = _clean_scalar(record.get("first"))
        last = _clean_scalar(record.get("last"))
        full_name = self._get_full_name(record)

        if first:
            first_tokens = first.split()
            if len(first_tokens) >= 2 and first_tokens[0].rstrip(".") in _HONORIFIC_PREFIXES:
                first = first_tokens[1]

        if full_name and not (first or last):
            tokens = full_name.split()
            if len(tokens) >= 2 and tokens[0].rstrip(".") in _HONORIFIC_PREFIXES:
                tokens = tokens[1:]
            if len(tokens) >= 2:
                first = tokens[0]
                last = tokens[-1]
            elif len(tokens) == 1:
                first = tokens[0]

        return full_name, first, last

    def _has_first_name_clash(
        self, first_a: str | None, first_b: str | None
    ) -> bool:
        """Return True if two non-empty first names clearly belong to different people."""
        if self.config.weights.name <= 0.0:
            return False
        if not first_a or not first_b:
            return False

        fa = first_a.rstrip(".")
        fb = first_b.rstrip(".")
        if not fa or not fb:
            return False

        # Single-letter initial matching full first name (e.g. 'j' vs 'john') is not a clash
        if (len(fa) == 1 and fb.startswith(fa)) or (len(fb) == 1 and fa.startswith(fb)):
            return False

        return fuzzy_score(fa, fb) <= self.config.first_name_clash_threshold
