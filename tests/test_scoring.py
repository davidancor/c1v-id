"""Tests for scoring functions."""

import pytest
from c1v_id import exact_match, fuzzy_score, score_pair


class TestExactMatch:
    """Tests for exact_match function."""

    def test_identical(self):
        assert exact_match("test", "test") is True

    def test_different(self):
        assert exact_match("test", "other") is False

    def test_case_sensitive(self):
        # exact_match should be case-sensitive
        assert exact_match("Test", "test") is False


class TestFuzzyScore:
    """Tests for fuzzy_score function."""

    def test_identical(self):
        score = fuzzy_score("Jonathan", "Jonathan")
        assert score == 1.0

    def test_similar(self):
        score = fuzzy_score("Jonathan", "Jon")
        assert 0.5 <= score <= 1.0

    def test_different(self):
        score = fuzzy_score("Jonathan", "Elizabeth")
        assert score < 0.5

    def test_one_empty(self):
        score = fuzzy_score("test", "")
        assert score == 0.0


class TestScorePair:
    """Tests for score_pair function."""

    def test_identical_records(self):
        record = {"email": "john@gmail.com", "last": "Doe"}
        score = score_pair(record, record, weights={"email_exact": 0.5, "name_address": 0.3})
        assert score >= 0.8

    def test_different_records(self):
        r1 = {"email": "john@gmail.com", "last": "Doe"}
        r2 = {"email": "jane@gmail.com", "last": "Smith"}
        score = score_pair(r1, r2, weights={"email_exact": 0.5, "name_address": 0.3})
        assert score < 0.5

    def test_partial_match(self):
        r1 = {"email": "john@gmail.com", "last": "Doe"}
        r2 = {"email": "john@gmail.com", "last": "Smith"}
        score = score_pair(r1, r2, weights={"email_exact": 0.5, "name_address": 0.3})
        # Email matches, name doesn't
        assert 0.3 <= score <= 0.7
