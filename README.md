# c1v-id

**Fast, explainable identity resolution for AI agents and CRMs — in 10 lines of Python.**

[![PyPI version](https://badge.fury.io/py/c1v-id.svg)](https://badge.fury.io/py/c1v-id)
[![CI](https://github.com/davidancor/c1v-id/actions/workflows/ci.yml/badge.svg)](https://github.com/davidancor/c1v-id/actions/workflows/ci.yml)
[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

Every AI agent, webhook, or ETL pipeline writing to a CRM faces the same decision: *is this person already in our system, or should we create a new record?* Naive fuzzy matching silently merges different people who share a name or city, while strict exact matching floods your CRM with duplicates.

**c1v-id** sits between incoming data and your system of record. It resolves duplicates in milliseconds using multi-pass blocking (~O(n)), a 5-tier General CRM matching ladder, contradiction-guarded clustering, and canonical UUID tracking — with **zero ML dependencies** and full **pandas 2.x & 3.x** compatibility.

---

## Why c1v-id

- **Safe on messy, sparse records:** Missing fields are treated as neutral (`0` evidence) — never renormalized to inflate a weak field like `name` into an `auto_merge`.
- **Explainable every time:** Every `match()` returns `decision`, `score`, `tier`, `reason`, `matched_on`, and per-field `field_scores`.
- **Built-in real-world guards:**
  - Role/shared inboxes (`info@`, `sales@`, `support@`, …) never auto-merge on email alone.
  - Shared-household detection routes spouses/family members sharing a phone, address, or family email (`John Doe` vs `Jane Doe`) to `needs_review` (`reason="possible_shared_household"`).
  - Address scoring uses `token_sort_ratio` plus a leading street-number veto so unrelated neighbors in the same city never false-match.
  - Contradiction-guarded Union-Find blocks transitive snowballing across conflicting UUIDs or distinct people.
- **Canonical UUID lifecycle:** Retains existing entity UUIDs on match, mints UUIDv4 for new golden records, and tracks full `source_ids` lineage.
- **Lightweight & typed:** Only 3 runtime dependencies (`pandas`, `rapidfuzz`, `pyyaml`), `py.typed`, `mypy --strict` clean.

---

## Installation

```bash
pip install c1v-id
# or
uv add c1v-id
```

Requires Python 3.10+ (`pandas >= 2.0`, `rapidfuzz >= 3.0`, `pyyaml >= 6.0`).

---

## Quick Start

### 1. Deduplicate a Batch into Golden Records

```python
from c1v_id import IdentityResolver

resolver = IdentityResolver()

records = [
    {"id": "crm-1", "first": "John", "last": "Doe", "phone": "(555) 123-4567", "email": "John.Doe+promo@gmail.com"},
    {"id": "web-2", "email": "johndoe@gmail.com"},  # sparse record still merges via Tier 1B
    {"id": "crm-3", "first": "Jane", "last": "Smith", "email": "jane@acme.com"},
]

golden = resolver.resolve(records)
print(golden[["uuid", "email", "first", "last", "source_count", "source_ids"]])
# 2 golden records: crm-1 + web-2 merged into one canonical UUID; crm-3 separate
```

### 2. Real-Time Pair Matching (`match`)

```python
from c1v_id import IdentityResolver

resolver = IdentityResolver()

# Tier 1B: personal email match (even with sparse fields)
res = resolver.match(
    {"email": "john@gmail.com", "name": "John"},
    {"email": "john@gmail.com", "name": "Johnny"},
)
print(res.decision, res.tier, res.reason, res.score)
# auto_merge tier_1b_contact contact_match 0.995

# Tier 0: shared household veto (same phone + address, clashing first names)
hh = resolver.match(
    {"first": "John", "last": "Doe", "phone": "555-111-1111", "address": "123 Main St"},
    {"first": "Jane", "last": "Doe", "phone": "555-111-1111", "address": "123 Main St"},
)
print(hh.decision, hh.tier, hh.reason)
# needs_review tier_0_veto possible_shared_household

# Tier 4: role inbox ignored — never auto-merges two people sharing info@
role = resolver.match(
    {"name": "John Doe", "email": "info@acme.com"},
    {"email": "info@acme.com"},
)
print(role.decision, role.tier, role.reason)
# no_match tier_4_no_match role_email_ignored
```

### 3. Check an Incoming Record Against Existing CRM Records (`find_matches`)

```python
incoming = {"email": "john@gmail.com", "name": "John"}
existing = [
    {"id": "1", "email": "john@gmail.com", "name": "John Doe"},
    {"id": "2", "email": "jane@gmail.com", "name": "Jane Doe"},
]

matches = resolver.find_matches(incoming, existing)
# [{'record': {'id': '1', ...}, 'match': {'score': 0.995, 'decision': 'auto_merge', 'tier': 'tier_1b_contact', ...}}]
```

---

## How Matching Works (General CRM 5-Tier Ladder)

Pairs are evaluated top-down across 5 independent quorum signals — **`name`** (`first + last` counted as **1** signal), **`email`** (personal non-role), **`phone`**, **`address`**, and **`postal`** — plus optional entity **`uuid`**:

| Tier | Condition | Decision | Reason Tag |
|---|---|---|---|
| **Tier 0 — Vetoes** | • Two distinct existing `uuid`s<br>• Contact/location match + clashing first names (e.g. `John Doe` vs `Jane Doe`; leading honorifics like `Mr.`/`Dr.` are stripped first) | `needs_review` *(never `auto_merge`)* | `uuid_conflict`, `possible_shared_household` |
| **Tier 1A — Entity UUID** | Exact normalized `uuid` match | `auto_merge` | `uuid_match` |
| **Tier 1B — Unique Contact** | Exact personal `email` **or** exact `phone`, with no strong-key contradiction and no Tier-0 clash | `auto_merge` | `contact_match` |
| **Tier 2 — 3-of-5 Quorum** | ≥ 3 of `{name, email, phone, address, postal}` agree, and not both `email` & `phone` contradicting | `auto_merge` | `quorum_3_of_5` *(or `4`/`5`)* |
| **Tier 3 — Review Band** | • 2 of 5 signals agree (e.g. `name + postal`)<br>• Tier-1B hit blocked by a single strong-key conflict (`same phone + diff email`) | `needs_review` | `quorum_2_of_5`, `strong_key_conflict` |
| **Tier 4 — Floor** | ≤ 1 signal agrees (`name` alone, `address` alone, role email only) | `no_match` | `insufficient_evidence`, `role_email_ignored` |

> **Shared households:** Users in the same household often share a phone, street address, postal code, or family email (`smithfamily@gmail.com`). Tier 0 catches clashing first names and routes them to `needs_review` (`reason="possible_shared_household"`) instead of collapsing two people into one golden record.

---

## UUID Lifecycle

Every golden record emitted by `resolve()` carries a canonical `uuid` (also exposed as `cluster_id`) and preserves input lineage in `source_ids` (auto-generating UUIDv4 for any row missing an `id`):

| Existing Data | Incoming Data | Behavior |
|---|---|---|
| Has `uuid` | **Matching** `uuid` | Tier-1A `auto_merge` — retains existing `uuid`. |
| Has `uuid` | **Different** `uuid` | Never silently merged (Tier-0 `uuid_conflict` if contact matches) — separate golden records keeping their own UUIDs. |
| Has `uuid` | **No** `uuid` | Matches via Tier 1B / Tier 2 → merges and **retains existing `uuid`**; unmatched incoming gets a new UUIDv4. |
| **No** `uuid` | **No** `uuid` | Matches via Tier 1B / Tier 2 → every output golden record gets a newly minted UUIDv4. |

---

## Configuration

All defaults work out of the box. Override any threshold, quorum size, blocking pass, role-email list, or survivorship rule via `ResolverConfig`:

```python
from c1v_id import (
    IdentityResolver,
    ResolverConfig,
    SurvivorshipRule,
    Thresholds,
    Weights,
)

config = ResolverConfig(
    thresholds=Thresholds(auto_merge=0.9, needs_review=0.7),
    weights=Weights(email=0.5, phone=0.3, name=0.15, address=0.05),
    quorum_min_matches=3,
    review_min_matches=2,
    uuid_field="uuid",
    blocking_strategies=["uuid_exact", "email_domain_last4", "phone_last7", "name_fsa", "postal_exact"],
    source_priority=["crm", "billing", "web"],
    survivorship_rules={
        "email": SurvivorshipRule.MOST_RECENT,
        "phone": SurvivorshipRule.MOST_RECENT,
        "name": SurvivorshipRule.LONGEST,
        "address": SurvivorshipRule.LONGEST,
    },
)

resolver = IdentityResolver(config=config)
```

---

## Low-Level Building Blocks

Use any stage directly in custom pipelines:

```python
from c1v_id import (
    # Normalization
    norm_email, is_role_email, norm_phone, norm_name, norm_address, norm_postal, norm_uuid, fsa,
    # Blocking
    uuid_exact, email_domain_last4, phone_last7, name_fsa, postal_exact, make_blocks, generate_pairs,
    # Scoring
    address_score, fuzzy_score, exact_match, score_pair,
    # Clustering & Golden Records
    UnionFind, build_golden_records, SurvivorshipRule,
)

norm_email("John.Doe+tag@Gmail.com")            # 'johndoe@gmail.com'
is_role_email("sales@acme.com")                 # True
norm_phone("+1 (555) 123-4567")                 # '5551234567'
norm_address("123 Main St., Toronto")           # '123 main street, toronto'
norm_postal("M5V 3A8")                          # 'M5V3A8'
address_score("123 main street", "456 main street")  # 0.0 (street-number veto)
```

---

## Comparison

| | **c1v-id** | **Splink** | **dedupe** | **Enterprise CDPs** |
|---|---|---|---|---|
| **Setup** | `pip install c1v-id` | Spark / DuckDB backend | Labeling session required | Sales cycle + cloud lock-in |
| **Hello World** | ~10 lines | 50+ lines | Training loop + model file | SDK + schema config |
| **Dependencies** | 3 (`pandas`, `rapidfuzz`, `pyyaml`) | SQL engine + plugins | 10+ | Hosted SaaS |
| **Best For** | AI agents, CRM doors, real-time & batch Python apps | Large-scale batch data linkage | Custom ML linkage with labeled pairs | Full marketing stack ($100K+/yr) |

---

## Development

```bash
git clone https://github.com/davidancor/c1v-id.git
cd c1v-id
pip install -e ".[dev]"

pytest tests/ -v
mypy src/c1v_id --ignore-missing-imports
ruff check src/
```

## License

MIT
