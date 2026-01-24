"""Tests for IdentityResolver high-level API."""

import pytest
import pandas as pd
from c1v_id import (
    IdentityResolver,
    MatchResult,
    ResolverConfig,
    Thresholds,
    Weights,
)


class TestMatchResult:
    """Tests for MatchResult dataclass."""

    def test_to_dict(self):
        result = MatchResult(
            score=0.95,
            decision="auto_merge",
            matched_on=["email"],
            field_scores={"email": 1.0, "phone": 0.0},
        )
        d = result.to_dict()
        assert d["score"] == 0.95
        assert d["decision"] == "auto_merge"
        assert "email" in d["matched_on"]


class TestThresholds:
    """Tests for Thresholds config."""

    def test_defaults(self):
        t = Thresholds()
        assert t.auto_merge == 0.9
        assert t.needs_review == 0.7

    def test_classify_auto_merge(self):
        t = Thresholds()
        assert t.classify(0.95) == "auto_merge"

    def test_classify_needs_review(self):
        t = Thresholds()
        assert t.classify(0.8) == "needs_review"

    def test_classify_no_match(self):
        t = Thresholds()
        assert t.classify(0.5) == "no_match"


class TestWeights:
    """Tests for Weights config."""

    def test_defaults(self):
        w = Weights()
        assert w.email == 0.5
        assert w.phone == 0.3

    def test_to_dict(self):
        w = Weights()
        d = w.to_dict()
        assert "email" in d
        assert "phone" in d

    def test_normalized(self):
        w = Weights(email=0.5, phone=0.5, name=0.0, address=0.0)
        n = w.normalized()
        assert n["email"] == 0.5
        assert n["phone"] == 0.5
        assert abs(sum(n.values()) - 1.0) < 0.001


class TestIdentityResolverMatch:
    """Tests for IdentityResolver.match() method."""

    def test_same_email(self):
        resolver = IdentityResolver()
        result = resolver.match(
            {"email": "john@gmail.com", "name": "John Doe"},
            {"email": "john@gmail.com", "name": "Johnny Doe"},
        )
        assert result.score > 0.9
        assert result.decision == "auto_merge"
        assert "email" in result.matched_on

    def test_same_phone(self):
        resolver = IdentityResolver()
        result = resolver.match(
            {"phone": "555-1234", "name": "John Doe"},
            {"phone": "555-1234", "name": "J Doe"},
        )
        assert result.score > 0.9
        assert "phone" in result.matched_on

    def test_different_records(self):
        resolver = IdentityResolver()
        result = resolver.match(
            {"email": "john@gmail.com"},
            {"email": "jane@gmail.com"},
        )
        # Even different emails can have some fuzzy similarity
        assert result.score < 0.9  # Not auto_merge

    def test_explainable_results(self):
        resolver = IdentityResolver()
        result = resolver.match(
            {"email": "john@gmail.com", "name": "John"},
            {"email": "john@gmail.com", "name": "Johnny"},
        )
        # Should have field_scores
        assert "email" in result.field_scores
        assert "name" in result.field_scores
        assert result.field_scores["email"] == 1.0


class TestIdentityResolverResolve:
    """Tests for IdentityResolver.resolve() method."""

    def test_merges_duplicates(self):
        resolver = IdentityResolver()
        records = [
            {"id": "r1", "email": "john@gmail.com", "name": "John Doe"},
            {"id": "r2", "email": "john@gmail.com", "name": "J. Doe"},
            {"id": "r3", "email": "jane@gmail.com", "name": "Jane Smith"},
        ]
        golden = resolver.resolve(records)
        assert len(golden) == 2  # r1+r2 merged, r3 separate

    def test_handles_dataframe(self):
        resolver = IdentityResolver()
        df = pd.DataFrame([
            {"id": "r1", "email": "john@gmail.com"},
            {"id": "r2", "email": "john@gmail.com"},
        ])
        golden = resolver.resolve(df)
        assert len(golden) == 1

    def test_golden_record_metadata(self):
        resolver = IdentityResolver()
        records = [
            {"id": "r1", "email": "john@gmail.com", "source": "crm"},
            {"id": "r2", "email": "john@gmail.com", "source": "web"},
        ]
        golden = resolver.resolve(records)
        assert len(golden) == 1
        assert golden.iloc[0]["source_count"] == 2
        assert "crm" in golden.iloc[0]["sources"]
        assert "web" in golden.iloc[0]["sources"]


class TestIdentityResolverFindMatches:
    """Tests for IdentityResolver.find_matches() method."""

    def test_finds_matches(self):
        resolver = IdentityResolver()
        incoming = {"email": "john@gmail.com", "name": "John"}
        existing = [
            {"id": "1", "email": "john@gmail.com", "name": "John Doe"},
            {"id": "2", "email": "jane@gmail.com", "name": "Jane Doe"},
        ]
        matches = resolver.find_matches(incoming, existing)
        assert len(matches) >= 1
        # Best match should be the one with same email
        assert matches[0]["record"]["id"] == "1"

    def test_custom_threshold(self):
        resolver = IdentityResolver()
        incoming = {"email": "john@gmail.com"}
        existing = [
            {"id": "1", "email": "john@gmail.com"},
            {"id": "2", "email": "jane@gmail.com"},
        ]
        # Very high threshold - only near-exact matches
        matches = resolver.find_matches(incoming, existing, threshold=0.99)
        assert len(matches) == 1

    def test_sorted_by_score(self):
        resolver = IdentityResolver()
        incoming = {"email": "john@gmail.com", "name": "John"}
        existing = [
            {"id": "1", "email": "john@gmail.com", "name": "John Doe"},
            {"id": "2", "email": "john@gmail.com", "name": "Jonathan"},
        ]
        matches = resolver.find_matches(incoming, existing)
        # Should be sorted by score descending
        if len(matches) >= 2:
            assert matches[0]["match"]["score"] >= matches[1]["match"]["score"]


class TestIdentityResolverConfig:
    """Tests for custom configuration."""

    def test_custom_thresholds(self):
        config = ResolverConfig(
            thresholds=Thresholds(auto_merge=0.99, needs_review=0.9)
        )
        resolver = IdentityResolver(config=config)
        result = resolver.match(
            {"email": "john@gmail.com", "name": "John"},
            {"email": "john@gmail.com", "name": "Johnny"},
        )
        # With 0.99 threshold, might not be auto_merge
        assert result.decision in ["needs_review", "auto_merge"]

    def test_custom_weights(self):
        config = ResolverConfig(
            weights=Weights(email=1.0, phone=0.0, name=0.0, address=0.0)
        )
        resolver = IdentityResolver(config=config)
        result = resolver.match(
            {"email": "john@gmail.com", "name": "John"},
            {"email": "john@gmail.com", "name": "Jane"},  # Different name
        )
        # With email-only weights, name difference shouldn't matter
        assert result.score == 1.0
