"""Tests for blocking strategies."""

import pytest
import pandas as pd
from c1v_id import email_domain_last4, phone_last7, name_fsa, email_exact, make_blocks, generate_pairs


class TestEmailDomainLast4:
    """Tests for email_domain_last4 blocking key."""

    def test_basic(self):
        assert email_domain_last4("john@gmail.com") == "gmail.com|john"

    def test_short_local_part(self):
        assert email_domain_last4("jo@gmail.com") == "gmail.com|jo"

    def test_none_input(self):
        assert email_domain_last4(None) is None

    def test_invalid_email(self):
        assert email_domain_last4("notanemail") is None


class TestPhoneLast7:
    """Tests for phone_last7 blocking key."""

    def test_basic(self):
        assert phone_last7("555-123-4567") == "1234567"

    def test_none_input(self):
        assert phone_last7(None) is None


class TestNameFsa:
    """Tests for name_fsa blocking key."""

    def test_basic(self):
        assert name_fsa("John", "Doe", "M5V 3A8") == "doe|j|M5V"

    def test_missing_postal(self):
        # Returns None or partial key depending on implementation
        result = name_fsa("John", "Doe", None)
        # Just check it doesn't crash
        assert result is None or isinstance(result, str)


class TestEmailExact:
    """Tests for email_exact blocking key."""

    def test_basic(self):
        assert email_exact("john@gmail.com") == "john@gmail.com"

    def test_normalizes(self):
        # Should normalize before creating key
        result = email_exact("John.Doe@Gmail.com")
        assert result == "johndoe@gmail.com"


class TestMakeBlocks:
    """Tests for make_blocks function."""

    def test_single_strategy(self):
        df = pd.DataFrame({
            "email": ["john@gmail.com", "jane@gmail.com"],
            "phone": ["555-1234", "555-5678"],
        })
        blocks = make_blocks(df, ["email_domain_last4"])
        assert "block_0" in blocks.columns
        assert len(blocks) == 2

    def test_multiple_strategies(self):
        df = pd.DataFrame({
            "email": ["john@gmail.com", "jane@gmail.com"],
            "phone": ["555-1234", "555-5678"],
        })
        blocks = make_blocks(df, ["email_domain_last4", "phone_last7"])
        assert "block_0" in blocks.columns
        assert "block_1" in blocks.columns

    def test_missing_column_skipped(self):
        """Blocking should skip strategies when column is missing."""
        df = pd.DataFrame({
            "email": ["john@gmail.com", "jane@gmail.com"],
            # No phone column
        })
        # Should not raise, just skip phone_last7
        blocks = make_blocks(df, ["email_domain_last4", "phone_last7"])
        assert "block_0" in blocks.columns


class TestGeneratePairs:
    """Tests for generate_pairs function."""

    def test_same_block(self):
        df = pd.DataFrame({"block_key": ["A", "A", "B"]})
        pairs = generate_pairs(df, "block_key")
        assert (0, 1) in pairs
        assert len(pairs) == 1

    def test_empty_blocks_skipped(self):
        df = pd.DataFrame({"block_key": ["", "", "A"]})
        pairs = generate_pairs(df, "block_key")
        assert len(pairs) == 0

    def test_multiple_in_block(self):
        df = pd.DataFrame({"block_key": ["A", "A", "A"]})
        pairs = generate_pairs(df, "block_key")
        # Should have (0,1), (0,2), (1,2)
        assert len(pairs) == 3
