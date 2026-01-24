# Features Research

> Research conducted 2026-01-24 for c1v-identity: AI-native identity resolution library for LLM/agent builders.

---

## Table Stakes (Must Have)

These features are baseline expectations from any identity resolution library. Users will reject solutions missing these.

| Feature | Description | Why Essential |
|---------|-------------|---------------|
| **Fuzzy String Matching** | Jaro-Winkler, Levenshtein, phonetic algorithms (Soundex, Metaphone) | Names have typos, transliterations, nicknames. Exact match fails 30-40% of cases. |
| **Blocking/Indexing** | Reduce O(n^2) comparisons via smart candidate selection | Without blocking, matching 100K records = 5 billion comparisons. Unusable at scale. |
| **Confidence Scores** | Return probability (0-1) of match, not just binary yes/no | Users need thresholds for different use cases: marketing (0.7) vs. fraud (0.95). |
| **Multiple Field Comparison** | Compare name + email + phone + address together | Single-field matching produces too many false positives. |
| **Configurable Weights** | Adjust importance of each field | Email match is stronger signal than first name match. |
| **Deduplication Mode** | Find duplicates within single dataset | Common use case: clean CRM before import. |
| **Record Linkage Mode** | Match records across two datasets | Common use case: join customer list with transaction history. |
| **Pandas/DataFrame Support** | Native integration with pandas DataFrames | 95% of Python data work uses pandas. No DataFrame support = no adoption. |

---

## Differentiators (Competitive Advantage)

Features that set c1v-identity apart from recordlinkage, dedupe, and splink.

| Feature | Description | Who Has It | Our Opportunity |
|---------|-------------|------------|-----------------|
| **One-Function API** | `is_same_person(record1, record2) -> MatchResult` | Nobody - all require setup pipelines | AI developers want drop-in, not data engineering projects. Simplest DX wins. |
| **Embedding-Based Matching** | Use sentence transformers for semantic similarity | dedupe-variable-embedding (addon) | Native support, not afterthought. "PennyLuck Drugs" matches "PennyLuck Pharmaceuticals". |
| **Explainable Results** | Human-readable "why matched" explanation | Senzing (commercial only) | Open-source explainability. Show: "Names 87% similar, same email domain, addresses 2km apart". |
| **LLM-Ready Output** | Return structured JSON for agent consumption | Nobody | Agents need parsed data, not DataFrames. Include confidence, explanation, next-action suggestions. |
| **Incremental/Real-Time** | Match new record against existing corpus | Splink (limited), Senzing | "Is this new signup someone we know?" - the core RAG memory use case. |
| **Zero Training Required** | Works out-of-box without labeled data | Splink (unsupervised EM) | Dedupe requires active learning. recordlinkage needs manual rules. We use pretrained models. |
| **Knowledge Graph Integration** | Output format for Neo4j, NetworkX entity graphs | Nobody native | GraphRAG is exploding. Direct integration = instant adoption. |
| **Async/Streaming Support** | Native async, generator-based for large datasets | Nobody | Modern Python apps are async. Blocking calls break agent workflows. |

---

## Anti-Features (Don't Build)

Features that seem valuable but should be avoided in v1.

| Feature | Why Avoid |
|---------|-----------|
| **GUI/Web Interface** | We're a library, not a platform. Let users build their own UI. Streamlit demo is fine. |
| **Database Connectors** | Don't build Postgres/MySQL connectors. Users import data themselves. Reduces maintenance burden. |
| **Active Learning Loop** | Requires user labeling effort. Breaks "just works" promise. Consider v2 after core adoption. |
| **Rule Builder DSL** | Custom DSLs fragment community. Use Python dict/dataclass config instead. |
| **Spark/Dask Backends** | Big data adds complexity. Target: <1M records on laptop. Recommend Splink for bigger. |
| **Privacy/PII Hashing** | Security feature creep. Point users to existing hashing libraries. |
| **Address Parsing** | Complex domain (international formats). Use usaddress/libpostal as preprocessing. |
| **Entity Clustering** | Grouping all duplicates into clusters is separate from pairwise matching. Phase 2 feature. |

---

## AI/RAG Specific Needs

What LLM/agent builders specifically require that traditional data engineers don't.

### 1. Memory Deduplication
**Problem:** Agent sees "John Smith at Acme Corp" and "J. Smith from ACME" in conversation history. Are they the same person?
**Need:** Lightweight, fast pairwise comparison that works on individual records (not batch).

### 2. Knowledge Graph Entity Merging
**Problem:** Building ERKG (Entity Resolved Knowledge Graph) from unstructured text. LLM extracts "Apple Inc", "Apple Computer", "Apple (company)".
**Need:** Merge suggestions with confidence scores. GraphRAG integration.

### 3. User Profile Consolidation
**Problem:** LangMem stores user facts across sessions. Same user might be identified by email, phone, or name.
**Need:** Namespace-aware matching. "Is this the same user_id across sessions?"

### 4. Conversational Entity Tracking
**Problem:** In multi-turn chat, user mentions "my colleague Sarah" then later "Sarah Johnson". Link them.
**Need:** Partial/progressive matching as more attributes become known.

### 5. Retrieval-Time Deduplication
**Problem:** RAG retrieves 10 chunks about "Microsoft Corp" and "MSFT" and "Microsoft Corporation".
**Need:** Pre-retrieval entity canonicalization or post-retrieval deduplication.

### 6. Confidence-Based Routing
**Problem:** Agent needs to decide: auto-merge high-confidence matches, ask user for low-confidence.
**Need:** Calibrated confidence scores with semantic thresholds (not just numeric).

### 7. Structured Output for Tool Calls
**Problem:** Agent tool use expects JSON, not pandas DataFrames.
**Need:** Pydantic models, TypedDict, JSON-serializable results.

---

## Recommended v1 Feature Set

Minimum viable, maximum impact. Ship in 2 weeks.

### Core API (Week 1)

```python
from c1v_identity import match, MatchResult

# Simplest possible API - THE differentiator
result: MatchResult = match(
    {"name": "John Smith", "email": "john@acme.com"},
    {"name": "J. Smith", "email": "jsmith@acme.com"}
)

print(result.score)        # 0.82
print(result.is_match)     # True (default threshold 0.7)
print(result.explanation)  # "Names 78% similar (Jaro-Winkler), email domains match"
print(result.to_dict())    # JSON-serializable for agents
```

### Batch Operations (Week 1)

```python
from c1v_identity import dedupe, link

# Deduplicate single dataset
duplicates = dedupe(df, fields=["name", "email", "phone"])

# Link two datasets
matches = link(customers_df, transactions_df, fields=["name", "email"])
```

### Configuration (Week 1)

```python
from c1v_identity import Matcher, FieldConfig

matcher = Matcher(
    fields=[
        FieldConfig("name", weight=2.0, method="jaro_winkler"),
        FieldConfig("email", weight=3.0, method="exact"),
        FieldConfig("phone", weight=1.5, method="numeric"),
    ],
    threshold=0.75
)

result = matcher.match(record1, record2)
```

### v1 Feature Checklist

| Feature | Priority | Notes |
|---------|----------|-------|
| `match(r1, r2)` single-call API | P0 | Core differentiator |
| MatchResult with score + explanation | P0 | Agent-friendly output |
| Jaro-Winkler, Levenshtein, exact | P0 | Table stakes |
| JSON-serializable results | P0 | LLM tool integration |
| Field weighting | P1 | Power users need this |
| `dedupe(df)` batch | P1 | Common use case |
| `link(df1, df2)` batch | P1 | Common use case |
| Blocking for batch operations | P1 | Performance at scale |
| Embedding similarity (optional) | P2 | Semantic matching |
| Async `match_async()` | P2 | Agent workflows |
| Confidence calibration | P2 | Actionable thresholds |

### Non-Goals for v1

- No Spark/distributed backends
- No GUI or web interface
- No active learning / training
- No database integrations
- No clustering (just pairwise)
- No international address parsing

---

## Competitive Positioning

| Library | Strengths | Weaknesses | Our Position |
|---------|-----------|------------|--------------|
| **recordlinkage** | Full-featured, academic-grade | Complex setup, no simple API | Simpler API, better DX |
| **dedupe** | ML-based accuracy | Requires training data | Zero-config default |
| **Splink** | Scale (100M+ records), probabilistic | Heavy setup, overkill for small | Lightweight alternative |
| **Senzing** | Best explainability, real-time | Commercial, expensive | Open-source explainability |
| **AWS Entity Resolution** | Managed service | Cloud lock-in, cost | Local-first, free |

### Our Tagline
> "Identity resolution that just works. One function call. Zero training. Built for AI."

---

## References

- [Python Record Linkage Toolkit](https://recordlinkage.readthedocs.io/)
- [Dedupe Library](https://docs.dedupe.io/)
- [Splink Documentation](https://moj-analytical-services.github.io/splink/)
- [Senzing Explainability](https://senzing.com/explainability/)
- [Neo4j Entity Resolved Knowledge Graphs](https://neo4j.com/blog/developer/entity-resolved-knowledge-graphs/)
- [LangChain Memory for Agents](https://www.blog.langchain.com/memory-for-agents/)
- [The Rise of Semantic Entity Resolution](https://towardsdatascience.com/the-rise-of-semantic-entity-resolution/)
- [AWS Entity Resolution](https://docs.aws.amazon.com/entityresolution/latest/userguide/what-is-service.html)
