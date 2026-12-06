"""
c1v-id: Identity resolution for AI applications.

Resolve duplicate records into unified golden records in 10 lines of Python.

Quick example:
    >>> from c1v_id import IdentityResolver
    >>> resolver = IdentityResolver()
    >>> records = [
    ...     {"email": "john@gmail.com", "name": "John Doe"},
    ...     {"email": "john@gmail.com", "name": "J. Doe"},
    ... ]
    >>> golden = resolver.resolve(records)
    >>> len(golden)
    1

Match two records:
    >>> result = resolver.match(
    ...     {"email": "john@gmail.com", "name": "John"},
    ...     {"email": "john@gmail.com", "name": "Johnny"}
    ... )
    >>> result.score, result.decision
    (0.95, 'auto_merge')

Low-level functions are also available for custom pipelines.
"""

__version__ = "0.2.0"

# High-level API (recommended)
# Blocking strategies
from c1v_id.blocking import (
    email_domain_last4,
    email_exact,
    generate_pairs,
    make_blocks,
    name_fsa,
    phone_last7,
    postal_exact,
    uuid_exact,
)

# Clustering
from c1v_id.clustering import (
    UnionFind,
    cluster_records,
)
from c1v_id.config import ResolverConfig, Thresholds, Weights

# Golden records
from c1v_id.golden import (
    DEFAULT_SURVIVORSHIP_RULES,
    SurvivorshipRule,
    build_golden_records,
    survivorship,
)

# Normalization functions
from c1v_id.normalize import (
    ROLE_EMAIL_PREFIXES,
    fsa,
    is_role_email,
    norm_address,
    norm_email,
    norm_name,
    norm_phone,
    norm_postal,
    norm_uuid,
)
from c1v_id.resolver import IdentityResolver, MatchResult

# Scoring functions
from c1v_id.scoring import (
    address_score,
    exact_match,
    fuzzy_score,
    score_pair,
)

__all__ = [
    # Version
    "__version__",
    # High-level API
    "IdentityResolver",
    "MatchResult",
    "ResolverConfig",
    "Thresholds",
    "Weights",
    # Normalization
    "ROLE_EMAIL_PREFIXES",
    "norm_email",
    "norm_phone",
    "norm_name",
    "norm_address",
    "norm_postal",
    "norm_uuid",
    "is_role_email",
    "fsa",
    # Blocking
    "uuid_exact",
    "email_domain_last4",
    "phone_last7",
    "name_fsa",
    "email_exact",
    "postal_exact",
    "make_blocks",
    "generate_pairs",
    # Scoring
    "address_score",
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
