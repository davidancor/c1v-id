"""Regression & acceptance tests for c1v-id 0.2.0:
- Pandas 2.x & 3.x missing-field safety and 'nan' corruption guards
- Neutral missing-field handling (no active-field weight renormalization)
- General CRM tiered rules (Tier 0 vetoes, Tier 1A/1B, Tier 2 3-of-5, Tier 3 review, Tier 4 floor)
- Shared-household needs_review tagging (possible_shared_household)
- Full UUID lifecycle (Scenarios 1a, 1b, 1c, 2 + auto-UUID input lineage)
- Cluster contradiction guard (prevents transitive snowballing)
"""

import uuid

import pandas as pd
import pytest

from c1v_id import (
    IdentityResolver,
    ResolverConfig,
    Weights,
    address_score,
    is_role_email,
    name_fsa,
    norm_address,
    norm_email,
    norm_name,
    norm_phone,
    norm_postal,
    norm_uuid,
)


def _is_valid_uuid4(val: object) -> bool:
    if not isinstance(val, str):
        return False
    try:
        parsed = uuid.UUID(val)
        return parsed.version == 4
    except ValueError:
        return False


class TestMissingFieldAndPandas3Safety:
    """Missing fields must never crash resolve() or turn into literal 'nan'."""

    @pytest.mark.parametrize(
        "missing_field",
        [
            "email",
            "phone",
            "name",
            "first",
            "last",
            "address",
            "postal",
            "uuid",
            "source",
            "updated_at",
        ],
    )
    def test_three_records_missing_any_field_never_crashes(self, missing_field: str):
        resolver = IdentityResolver()
        u1 = str(uuid.uuid4())
        u2 = str(uuid.uuid4())
        records = [
            {
                "id": "r1",
                "uuid": u1,
                "email": "john@gmail.com",
                "phone": "555-123-4567",
                "first": "John",
                "last": "Doe",
                "name": "John Doe",
                "address": "123 Main St",
                "postal": "M5V 3A8",
                "source": "crm",
                "updated_at": "2025-01-01",
            },
            {
                "id": "r2",
                "uuid": u1,
                "email": "john@gmail.com",
                "phone": "555-123-4567",
                "first": "John",
                "last": "Doe",
                "name": "John Doe",
                "address": "123 Main St",
                "postal": "M5V 3A8",
                "source": "web",
                "updated_at": "2025-01-02",
            },
            {
                "id": "r3",
                "uuid": u2,
                "email": "jane@gmail.com",
                "phone": "555-999-8888",
                "first": "Jane",
                "last": "Smith",
                "name": "Jane Smith",
                "address": "456 Oak Ave",
                "postal": "M5V 1A1",
                "source": "crm",
                "updated_at": "2025-01-03",
            },
        ]
        del records[1][missing_field]

        golden = resolver.resolve(records)
        assert len(golden) == 2

    def test_sparse_email_only_record_merges_without_nan_corruption(self):
        """Record 1 has first/last/phone/email; Record 2 has only matching email."""
        resolver = IdentityResolver()
        records = [
            {
                "id": "1",
                "first": "John",
                "last": "Doe",
                "phone": "555-123-4567",
                "email": "john@gmail.com",
            },
            {"id": "2", "email": "john@gmail.com"},
            {
                "id": "3",
                "first": "Jane",
                "last": "Smith",
                "phone": "555-999-8888",
                "email": "jane@gmail.com",
            },
        ]
        golden = resolver.resolve(records)
        assert len(golden) == 2
        john_row = golden[golden["email"] == "john@gmail.com"].iloc[0]
        assert john_row["source_count"] == 2
        assert john_row["first"] == "john"
        assert john_row["last"] == "doe"

    def test_missing_name_does_not_become_literal_nan(self):
        resolver = IdentityResolver()
        records = [
            {"id": "1", "email": "a@example.com", "name": "John Doe"},
            {"id": "2", "email": "a@example.com"},
        ]
        golden = resolver.resolve(records)
        assert len(golden) == 1
        assert golden.iloc[0]["name"] == "john doe"

    def test_normalizers_and_blocking_safe_on_nan_and_pd_na(self):
        for bad in (None, float("nan"), pd.NA):
            assert norm_email(bad) is None  # type: ignore[arg-type]
            assert norm_phone(bad) is None  # type: ignore[arg-type]
            assert norm_name(bad) is None  # type: ignore[arg-type]
            assert norm_address(bad) is None  # type: ignore[arg-type]
            assert norm_postal(bad) is None  # type: ignore[arg-type]
            assert norm_uuid(bad) is None
            assert name_fsa(bad, bad, bad) is None  # type: ignore[arg-type]
            assert name_fsa(bad, "Doe", bad) == "doe||"  # type: ignore[arg-type]


class TestGeneralCRMTieredTruthTable:
    """Verify every row of the General CRM 5-tier truth table."""

    def test_tier_1b_sparse_personal_email_auto_merges(self):
        resolver = IdentityResolver()
        res = resolver.match(
            {"first": "John", "last": "Doe", "phone": "555-123-4567", "email": "john@gmail.com"},
            {"email": "john@gmail.com"},
        )
        assert res.decision == "auto_merge"
        assert res.tier == "tier_1b_contact"
        assert "email" in res.matched_on

    def test_role_email_ignored_no_match(self):
        resolver = IdentityResolver()
        assert is_role_email("info@acme.com") is True
        assert is_role_email("john@acme.com") is False

        res = resolver.match(
            {"name": "John Doe", "email": "info@acme.com"},
            {"email": "info@acme.com"},
        )
        assert res.decision == "no_match"
        assert res.tier == "tier_4_no_match"
        assert res.reason == "role_email_ignored"

    def test_same_name_diff_email_diff_phone_no_match(self):
        resolver = IdentityResolver()
        res = resolver.match(
            {"name": "John Smith", "email": "a@x.com", "phone": "555-111-1111"},
            {"name": "John Smith", "email": "b@y.com", "phone": "555-222-2222"},
        )
        assert res.decision == "no_match"
        assert res.tier == "tier_4_no_match"

    def test_same_name_disjoint_email_and_phone_no_match(self):
        """Removing weight renormalization stops name alone from scoring 1.0."""
        resolver = IdentityResolver()
        res = resolver.match(
            {"name": "John Smith", "email": "a@x.com"},
            {"name": "John Smith", "phone": "555-222-2222"},
        )
        assert res.decision == "no_match"
        assert res.tier == "tier_4_no_match"
        assert res.score < 0.7

        # Even tiny custom name weight never inflates
        tiny = IdentityResolver(
            ResolverConfig(weights=Weights(email=0.5, phone=0.49, name=0.01, address=0.0))
        )
        res_tiny = tiny.match(
            {"first": "John", "last": "Smith", "email": "a@x.com"},
            {"first": "John", "last": "Smith", "phone": "555-222-2222"},
        )
        assert res_tiny.decision == "no_match"

    def test_similar_different_emails_plus_same_name_never_auto_merges(self):
        """Mismatched emails must not fuzzy-score into auto_merge."""
        resolver = IdentityResolver()
        res = resolver.match(
            {"name": "John Smith", "email": "john.smith@companyA.com"},
            {"name": "John Smith", "email": "john.smith@companyB.com"},
        )
        assert res.decision == "no_match"
        assert res.field_scores["email"] == 0.0

    def test_tier_2_three_of_five_name_address_postal_auto_merges(self):
        resolver = IdentityResolver()
        a = {"name": "John Smith", "address": "123 Main St", "postal": "M5V 3A8"}
        b = {"name": "John Smith", "address": "123 Main St", "postal": "m5v3a8"}
        res = resolver.match(a, b)
        assert res.decision == "auto_merge"
        assert res.tier == "tier_2_quorum"
        assert res.reason == "quorum_3_of_5"

        # End-to-end in resolve(): blocking pairs records with name/address/postal
        golden = resolver.resolve([a, b])
        assert len(golden) == 1

    def test_tier_3_two_of_five_name_postal_needs_review(self):
        """Split first + last counts as 1 signal, not 2 (no name + ZIP false merge)."""
        resolver = IdentityResolver()
        res = resolver.match(
            {"first": "John", "last": "Smith", "postal": "M5V 3A8"},
            {"first": "John", "last": "Smith", "postal": "M5V 3A8"},
        )
        assert res.decision == "needs_review"
        assert res.tier == "tier_3_review"
        assert res.reason == "quorum_2_of_5"

    def test_tier_2_three_of_five_overrides_single_stale_email(self):
        resolver = IdentityResolver()
        res = resolver.match(
            {
                "name": "John Doe",
                "phone": "555-111-1111",
                "address": "123 Main St",
                "email": "old@co.com",
            },
            {
                "name": "John Doe",
                "phone": "555-111-1111",
                "address": "123 Main St",
                "email": "new@co.com",
            },
        )
        assert res.decision == "auto_merge"
        assert res.tier == "tier_2_quorum"
        assert res.reason == "quorum_3_of_5"

    def test_tier_0_shared_household_needs_review(self):
        """Shared phone + address with clashing first names -> possible_shared_household."""
        resolver = IdentityResolver()
        a = {
            "first": "John",
            "last": "Doe",
            "phone": "555-111-1111",
            "address": "123 Main St",
        }
        b = {
            "first": "Jane",
            "last": "Doe",
            "phone": "555-111-1111",
            "address": "123 Main St",
        }
        res = resolver.match(a, b)
        assert res.decision == "needs_review"
        assert res.tier == "tier_0_veto"
        assert res.reason == "possible_shared_household"

        # resolve() must NOT collapse spouses into one golden record
        golden = resolver.resolve([a, b])
        assert len(golden) == 2

    def test_tier_0_shared_family_email_needs_review(self):
        """Shared family email with clearly distinct first names -> possible_shared_household."""
        resolver = IdentityResolver()
        res = resolver.match(
            {"name": "David Smith", "email": "smithfamily@gmail.com"},
            {"name": "Sarah Smith", "email": "smithfamily@gmail.com"},
        )
        assert res.decision == "needs_review"
        assert res.tier == "tier_0_veto"
        assert res.reason == "possible_shared_household"

    def test_unrelated_same_city_addresses_never_trigger_shared_household(self):
        """WRatio regression: shared 'Toronto' token or street suffix must not match addresses."""
        resolver = IdentityResolver()
        pairs = [
            (
                {"name": "Alice Wong", "address": "123 King St W, Toronto, ON, Canada"},
                {"name": "Bob Patel", "address": "999 Queen Ave, Toronto"},
            ),
            (
                {"name": "Alice Wong", "address": "45 Bloor St E, Toronto, ON M4W 1A9"},
                {"name": "Bob Patel", "address": "Toronto"},
            ),
            (
                {"name": "Alice Wong", "address": "123 Main St, Toronto"},
                {"name": "Bob Patel", "address": "456 Main St, Toronto"},
            ),
            (
                {"name": "Alice Wong", "address": "123A Main St"},
                {"name": "Bob Patel", "address": "123B Main St"},
            ),
        ]
        for a, b in pairs:
            res = resolver.match(a, b)
            assert res.decision == "no_match", f"Unexpected {res} for {a} vs {b}"
            assert "address" not in res.matched_on

    def test_address_score_abbreviations_and_street_number_veto(self):
        assert address_score(
            norm_address("123 Main St."), norm_address("123 Main Street")
        ) == 1.0
        assert address_score(
            norm_address("123 Main St, Toronto"), norm_address("123 Main Street, Toronto")
        ) == 1.0
        assert address_score(
            norm_address("123 Main St"), norm_address("456 Main St")
        ) == 0.0

    def test_honorific_prefix_does_not_trigger_shared_household(self):
        resolver = IdentityResolver()
        res = resolver.match(
            {"name": "Mr. John Paul Doe", "email": "john@gmail.com", "phone": "555-123-4567"},
            {"name": "John Paul Doe", "email": "john@gmail.com", "phone": "555-123-4567"},
        )
        assert res.decision == "auto_merge"
        assert res.tier == "tier_1b_contact"


class TestUUIDLifecycleAndClusterGuard:
    """Verify Scenarios 1a, 1b, 1c, 2, input lineage UUIDs, and cluster guards."""

    def test_scenario_1a_matching_uuid_auto_merges_and_retains_uuid(self):
        resolver = IdentityResolver()
        u1 = str(uuid.uuid4())
        records = [
            {"id": "r1", "uuid": u1, "email": "john@old.com", "name": "John Doe"},
            {"id": "r2", "uuid": u1.upper(), "email": "john@new.com", "name": "Johnny Doe"},
        ]
        res = resolver.match(records[0], records[1])
        assert res.decision == "auto_merge"
        assert res.tier == "tier_1a_uuid"

        golden = resolver.resolve(records)
        assert len(golden) == 1
        assert golden.iloc[0]["uuid"] == u1
        assert golden.iloc[0]["cluster_id"] == u1

    def test_scenario_1b_conflicting_uuid_veto_and_separate_golden_records(self):
        resolver = IdentityResolver()
        u1 = str(uuid.uuid4())
        u2 = str(uuid.uuid4())
        a = {"id": "r1", "uuid": u1, "email": "john@gmail.com", "name": "John Doe"}
        b = {"id": "r2", "uuid": u2, "email": "john@gmail.com", "name": "John Doe"}

        res = resolver.match(a, b)
        assert res.decision == "needs_review"
        assert res.tier == "tier_0_veto"
        assert res.reason == "uuid_conflict"

        golden = resolver.resolve([a, b])
        assert len(golden) == 2
        assert set(golden["uuid"]) == {u1, u2}

    def test_scenario_1c_existing_uuid_incoming_no_uuid(self):
        resolver = IdentityResolver()
        u1 = str(uuid.uuid4())
        records = [
            {"id": "r1", "uuid": u1, "email": "john@gmail.com", "name": "John Doe"},
            {"id": "r2", "email": "john@gmail.com"},
            {"id": "r3", "email": "other@gmail.com", "name": "Other Person"},
        ]
        golden = resolver.resolve(records)
        assert len(golden) == 2

        john = golden[golden["email"] == "john@gmail.com"].iloc[0]
        other = golden[golden["email"] == "other@gmail.com"].iloc[0]
        assert john["uuid"] == u1
        assert john["cluster_id"] == u1
        assert john["source_count"] == 2
        assert _is_valid_uuid4(other["uuid"])
        assert other["uuid"] != u1

    def test_scenario_2_no_uuids_mints_golden_and_input_uuids(self):
        resolver = IdentityResolver()
        records = [
            {"email": "john@gmail.com", "name": "John Doe"},
            {"email": "john@gmail.com", "name": "J. Doe"},
            {"email": "jane@gmail.com", "name": "Jane Smith"},
        ]
        golden = resolver.resolve(records)
        assert len(golden) == 2
        for _, row in golden.iterrows():
            assert _is_valid_uuid4(row["uuid"])
            assert row["cluster_id"] == row["uuid"]
            for src_id in row["source_ids"]:
                assert _is_valid_uuid4(src_id)
        assert len(set(golden["uuid"])) == 2

    def test_cluster_guard_blocks_transitive_uuid_merge(self):
        """A (uuid=U1, email=e1) -- B (no uuid, email=e1, phone=p1) -- C (uuid=U2, phone=p1)."""
        resolver = IdentityResolver()
        u1 = str(uuid.uuid4())
        u2 = str(uuid.uuid4())
        records = [
            {"id": "1", "uuid": u1, "email": "john@gmail.com", "name": "John Doe"},
            {"id": "2", "email": "john@gmail.com", "phone": "555-123-4567", "name": "John Doe"},
            {"id": "3", "uuid": u2, "phone": "555-123-4567", "name": "John Doe"},
        ]
        golden = resolver.resolve(records)
        assert len(golden) == 2
        assert set(golden["uuid"]) == {u1, u2}

    def test_cluster_guard_blocks_three_record_name_bridge(self):
        """A (e1, p1) + B (name only) + C (e2, p2) must NOT merge into 1 cluster."""
        resolver = IdentityResolver()
        records = [
            {
                "id": "1",
                "first": "John",
                "last": "Smith",
                "email": "a@alpha.com",
                "phone": "555-111-1111",
            },
            {"id": "2", "first": "John", "last": "Smith"},
            {
                "id": "3",
                "first": "John",
                "last": "Smith",
                "email": "b@beta.org",
                "phone": "555-222-2222",
            },
        ]
        golden = resolver.resolve(records)
        assert len(golden) == 3

    def test_empty_and_source_priority_without_updated_at(self):
        resolver = IdentityResolver(ResolverConfig(source_priority=["crm", "web"]))
        assert resolver.resolve([]).empty
        assert resolver.resolve(pd.DataFrame()).empty

        records = [
            {"id": "1", "email": "john@gmail.com", "source": "web", "name": "J Doe"},
            {"id": "2", "email": "john@gmail.com", "source": "crm", "name": "John Doe"},
        ]
        golden = resolver.resolve(records)
        assert len(golden) == 1
        assert golden.iloc[0]["source_count"] == 2
