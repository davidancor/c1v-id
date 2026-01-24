# Research Summary

> Synthesis of stack, features, architecture, and pitfalls research for c1v-identity library extraction
> Research conducted: 2026-01-24

---

## Key Findings

### Stack

- **Polars over pandas**: 10x faster, better memory efficiency, native lazy execution, modern typing (polars>=1.0.0)
- **Python 3.10+ minimum**: SPEC 0 alignment, modern typing features (union syntax, match statements), ecosystem dropping 3.9 in 2025
- **Minimal core dependencies**: rapidfuzz (string similarity), pydantic (validation), numpy (numerics) - no heavy deps in core; use optional extras for ML/embeddings
- **Modern tooling**: Hatchling (build), uv (package manager), ruff (lint/format), mypy (types), pytest (tests)
- **src layout**: Industry standard, prevents import issues, smaller wheels, professional library signal

### Features

- **One-liner API is the differentiator**: `match(record1, record2) -> MatchResult` - competitors require multi-step pipelines, we offer drop-in simplicity
- **AI-native focus**: LLM-ready JSON output, explainable results, embedding-based matching, streaming for RAG pipelines, zero training required
- **Table stakes required**: Fuzzy matching (Jaro-Winkler, Levenshtein), blocking/indexing (avoid O(n²)), confidence scores, multi-field comparison, DataFrame support
- **Anti-features to avoid**: GUI, database connectors, active learning loops, custom DSL, Spark/Dask backends - these add complexity without adoption value
- **RAG-specific needs**: Memory deduplication, knowledge graph entity merging, conversational entity tracking, retrieval-time deduplication

### Architecture

- **Single entry point**: `IdentityResolver` class with `resolve()`, `match()`, `compare()` methods - flat namespace, not nested submodules
- **Dataclass-based config**: ThresholdConfig, WeightConfig, SurvivorshipConfig with YAML support - no pydantic dependency required
- **Extensibility via ABC + callable**: BlockingRule and Comparator base classes for power users, accept plain functions for simple cases
- **Start flat, split later**: Begin with single files (blocking.py, comparators.py), split into subdirectories only when files exceed 300 lines
- **Type hints everywhere**: Full coverage, py.typed marker, mypy strict mode - modern Python libraries require this

### Pitfalls to Avoid

- **Missing documentation kills adoption**: 5 minutes to figure it out or developers bounce - need quickstart with copy-paste examples
- **Heavy dependencies destroy trial**: Avoid torch/spark in core; PyPI installs >30s lose impatient devs - use optional extras
- **Complex API surface**: If first result needs >10 lines, adoption dies - "simple things simple, complex things possible"
- **Breaking changes destroy trust**: Semantic versioning mandatory, deprecation warnings, migration guides - API churn is fatal
- **Competitor weaknesses**: recordlinkage (abandoned since 2022), dedupe (slow, requires training), splink (heavy setup) - all lack LLM integration
- **Show HN failure modes**: Vague titles, marketing speak, signup walls, defensive responses kill momentum - be specific, factual, open

---

## Actionable Recommendations

### For v1 Release (2 weeks)

1. **Implement one-liner API first**
   ```python
   from c1v_identity import match, MatchResult

   result: MatchResult = match(
       {"name": "John Smith", "email": "john@acme.com"},
       {"name": "J. Smith", "email": "jsmith@acme.com"}
   )
   # Returns: score, is_match, explanation (English), to_dict() for agents
   ```

2. **Core dependencies only**: rapidfuzz, pydantic, numpy - no pandas/polars in required deps (support both via adapters)

3. **Complete these P0 features**:
   - Fuzzy string matching (Jaro-Winkler, Levenshtein, exact)
   - Multi-field comparison with weights
   - Explainable results ("Names 78% similar, email domains match")
   - JSON-serializable output for LLM tool calls
   - Blocking strategies for batch operations

4. **Package structure**:
   ```
   c1v-identity/
   ├── src/c1v_identity/
   │   ├── __init__.py         # Public API exports
   │   ├── resolver.py         # IdentityResolver class
   │   ├── config.py           # Dataclass configuration
   │   ├── exceptions.py       # C1VError hierarchy
   │   ├── blocking.py         # Blocking strategies (single file)
   │   ├── comparators.py      # Similarity functions (single file)
   │   ├── clustering.py       # Union-Find
   │   ├── normalizers.py      # Preprocessing
   │   └── py.typed            # PEP 561 marker
   ├── tests/
   ├── pyproject.toml
   └── README.md
   ```

5. **Documentation minimum**:
   - README: Problem statement, `pip install`, 5-line example, benchmarks vs competitors
   - API reference with docstrings (NumPy format)
   - Jupyter notebook example in /examples

6. **Testing requirements**:
   - pytest with >90% coverage
   - CI matrix: Python 3.10, 3.11, 3.12, 3.13 on Linux, macOS, Windows
   - Benchmark suite vs recordlinkage/dedupe/splink
   - mypy strict mode passing

### For Launch (Week 3)

1. **Show HN preparation**:
   - Title: "Show HN: c1v-identity - Match millions of records in minutes using LLM embeddings (open source)"
   - Target: Monday-Wednesday 9-10am EST
   - Link to GitHub repo (not docs site)
   - Pre-write intro comment: personal story, technical depth, ask for feedback

2. **Demo assets ready**:
   - Google Colab notebook that runs immediately (no signup)
   - Benchmark results table in README
   - GIF showing one-liner API in action

3. **Engagement plan**:
   - Respond to every comment for 4-6 hours
   - Never defensive, thank all feedback
   - Answer with data not emotions

4. **Maintenance foundation**:
   - 2+ maintainers committed
   - Weekly issue triage schedule
   - Semantic versioning policy documented
   - Dependabot enabled
   - CHANGELOG.md template ready

5. **Differentiation messaging**:
   - "AI-native" - built for LLM era, not retrofitted
   - "Zero config" - works out of box, no training data required
   - "Explainable" - English explanations for match decisions
   - "Active" - commit activity beats competitors' abandonment

---

## Open Questions

### Technical Decisions

1. **Polars vs pandas for batch operations?**
   - Option A: Support both via adapters, let user choose
   - Option B: Default to polars, provide pandas compatibility layer
   - **Recommendation**: Support both, but internal implementation uses polars for performance

2. **Embedding model for semantic matching?**
   - sentence-transformers/all-MiniLM-L6-v2 (fast, lightweight)
   - OpenAI ada-002 via optional API key
   - Both as optional extras?
   - **Recommendation**: sentence-transformers in `[embeddings]` extra, no API keys required

3. **Blocking strategy defaults?**
   - email_domain_last4 + phone_last7 (safe defaults)
   - Or adaptive blocking based on data inspection?
   - **Recommendation**: Conservative defaults, provide pre-built strategies for common schemas

4. **Threshold calibration?**
   - Hardcoded defaults (auto_merge=0.9, needs_review=0.7)
   - Or calculate from data distribution?
   - **Recommendation**: Start hardcoded, add calibration in v0.2.0

### Product Strategy

1. **Scope for v1 - deduplication only or also record linkage?**
   - Dedupe (single dataset) is simpler, more common use case
   - Linkage (two datasets) requires different API
   - **Recommendation**: Support both, unified API: `dedupe(df)` and `link(df1, df2)`

2. **Clustering in v1?**
   - Grouping all duplicates into clusters vs pairwise matching only
   - **Recommendation**: v1 returns clusters (via Union-Find), not just pairs - users expect this

3. **Golden record creation?**
   - Field-level survivorship rules (newest, longest, source priority)
   - Or just return cluster membership?
   - **Recommendation**: Include basic survivorship - critical for usability

### Launch Strategy

1. **PyPI name availability?**
   - `c1v-identity` available?
   - Alternative: `identity-resolver`, `entity-matcher`?
   - **Action needed**: Check PyPI before building

2. **License choice?**
   - MIT (most permissive, maximizes adoption)
   - Apache 2.0 (patent protection)
   - **Recommendation**: MIT - matches competitor licenses, no adoption friction

3. **Pre-launch testers?**
   - Recruit 5-10 AI developers for private beta?
   - Or launch directly to Show HN?
   - **Recommendation**: 2-3 trusted testers for API feedback, then public launch

---

## Next Steps

1. **Immediate (Next Session)**:
   - Verify PyPI name `c1v-identity` available
   - Create project structure with src layout
   - Implement `match()` function with MatchResult
   - Write 3 core comparators: exact, jaro_winkler, levenshtein

2. **Week 1**:
   - Complete IdentityResolver class
   - Blocking strategies (email, phone, name)
   - Batch dedupe and link functions
   - Test suite with >90% coverage

3. **Week 2**:
   - Documentation (README, API reference, examples)
   - Benchmark against competitors
   - PyPI package preparation
   - Pre-launch testing

4. **Week 3**:
   - Show HN launch
   - Community engagement
   - Issue triage and quick fixes
   - Plan v0.2.0 roadmap based on feedback
