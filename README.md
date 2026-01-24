# c1v-id

**Identity resolution for AI applications**

AI agents that interact with customers, CRMs, or any system of record face a critical decision point: *is this person already in our system, or should we create a new record?* Because both input and existing data are often messy, agents can confuse customer records, pollute data with duplicates, or deliver poor customer experiences.

**c1v-id** is an open-source identity resolution library that sits between the agent and the system of record, answering identity queries in milliseconds. It uses probabilistic record linkage with blocking strategies (~O(n) vs naive O(n²)), weighted multi-field scoring, and transitive clustering. Designed as a drop-in for LangChain agents, n8n workflows, and RAG pipelines. Zero ML dependencies. Configurable survivorship rules.

## Installation

```bash
pip install c1v-id
```

## Quick Start

```python
from c1v_id import norm_email, fuzzy_score, UnionFind, SurvivorshipRule

# Normalize messy data
norm_email("John.Doe+spam@Gmail.com")  # → 'johndoe@gmail.com'

# Fuzzy match names
fuzzy_score("Jonathan", "Jon")  # → 0.90

# Cluster matching records transitively
uf = UnionFind([1, 2, 3])
uf.union(1, 2)  # 1 matches 2
uf.union(2, 3)  # 2 matches 3 → so 1 matches 3
uf.get_clusters()  # → {1: [1, 2, 3]}

# Configure how merged records pick winning values
SurvivorshipRule.MOST_RECENT   # Use most recently updated
SurvivorshipRule.LONGEST       # Use longest value (good for addresses)
SurvivorshipRule.SOURCE_PRIORITY  # Prefer trusted sources
```

## Core Concepts

| Concept | What It Does | Why It Matters |
|---------|--------------|----------------|
| **Normalization** | Cleans emails, phones, names | `John.Doe+tag@Gmail.com` → `johndoe@gmail.com` |
| **Blocking** | Groups likely matches | Reduces O(n²) to ~O(n) |
| **Scoring** | Calculates similarity | Weighted fuzzy matching across fields |
| **Clustering** | Groups transitive matches | If A≈B and B≈C, then A∈C |
| **Golden Records** | Merges duplicates | Best value wins per survivorship rules |

## API Reference

### Normalization

```python
from c1v_id import norm_email, norm_phone, norm_name, norm_address, fsa

norm_email("John.Doe+tag@Gmail.com")  # 'johndoe@gmail.com'
norm_phone("(555) 123-4567")          # '5551234567'
norm_name("  JOHN   DOE  ")           # 'john doe'
norm_address("123 Main St.")          # '123 main street'
fsa("M5V 3A8")                        # 'M5V'
```

### Blocking

```python
from c1v_id import email_domain_last4, phone_last7, name_fsa, make_blocks

email_domain_last4("john@gmail.com")      # 'gmail.com|john'
phone_last7("555-123-4567")               # '1234567'
name_fsa("John", "Doe", "M5V 3A8")        # 'doe|j|M5V'

# Apply to DataFrame
blocks = make_blocks(df, ["email_domain_last4", "phone_last7"])
```

### Scoring

```python
from c1v_id import exact_match, fuzzy_score, score_pair

exact_match("test", "test")                    # True
fuzzy_score("Jonathan", "Jon")                 # 0.90
fuzzy_score("Smith", "Smyth", method="jaro_winkler")  # 0.96

# Weighted multi-field scoring
score_pair(
    {"email": "john@gmail.com", "last": "Doe"},
    {"email": "john@gmail.com", "last": "Doe"},
    weights={"email_exact": 0.5, "name_address": 0.3}
)  # 0.8
```

### Clustering

```python
from c1v_id import UnionFind, cluster_records

uf = UnionFind([1, 2, 3, 4, 5])
uf.union(1, 2)
uf.union(2, 3)
uf.find(1) == uf.find(3)  # True (transitive)
uf.get_clusters()         # {1: [1, 2, 3], 4: [4], 5: [5]}
```

### Golden Records

```python
from c1v_id import build_golden_records, SurvivorshipRule

rules = {
    "email": SurvivorshipRule.MOST_RECENT,
    "address": SurvivorshipRule.LONGEST,
    "first": SurvivorshipRule.FIRST_NON_NULL,
}

golden = build_golden_records(df, clusters, rules, source_priority=["crm", "web"])
```

## License

MIT
