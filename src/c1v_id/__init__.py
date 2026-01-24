"""
c1v-id: Identity resolution for AI applications.

Resolve duplicate records into unified golden records in 10 lines of Python.

Quick example:
    >>> from c1v_id import norm_email, UnionFind, SurvivorshipRule
    >>> norm_email("John.Doe+tag@Gmail.com")
    'johndoe@gmail.com'

Full pipeline:
    1. Normalize data (norm_email, norm_phone, norm_name)
    2. Create blocking keys (email_domain_last4, phone_last7, name_fsa)
    3. Score pairs within blocks (score_pair, fuzzy_score)
    4. Cluster matches transitively (UnionFind, cluster_records)
    5. Build golden records (build_golden_records, SurvivorshipRule)
"""

__version__ = "0.1.0"

# Normalization functions
from c1v_id.normalize import (
    norm_email,
    norm_phone,
    norm_name,
    norm_address,
    fsa,
)

# Blocking strategies
from c1v_id.blocking import (
    email_domain_last4,
    phone_last7,
    name_fsa,
    email_exact,
    make_blocks,
    generate_pairs,
)

# Scoring functions
from c1v_id.scoring import (
    exact_match,
    fuzzy_score,
    score_pair,
)

# Clustering
from c1v_id.clustering import (
    UnionFind,
    cluster_records,
)

# Golden records
from c1v_id.golden import (
    SurvivorshipRule,
    survivorship,
    build_golden_records,
    DEFAULT_SURVIVORSHIP_RULES,
)

__all__ = [
    # Version
    "__version__",
    # Normalization
    "norm_email",
    "norm_phone",
    "norm_name",
    "norm_address",
    "fsa",
    # Blocking
    "email_domain_last4",
    "phone_last7",
    "name_fsa",
    "email_exact",
    "make_blocks",
    "generate_pairs",
    # Scoring
    "exact_match",
    "fuzzy_score",
    "score_pair",
    # Clustering
    "UnionFind",
    "cluster_records",
    # Golden records
    "SurvivorshipRule",
    "survivorship",
    "build_golden_records",
    "DEFAULT_SURVIVORSHIP_RULES",
]
