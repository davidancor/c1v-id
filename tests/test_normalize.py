"""Tests for normalization functions."""

import pytest
from c1v_id import norm_email, norm_phone, norm_name, norm_address, fsa


class TestNormEmail:
    """Tests for email normalization."""

    def test_lowercase(self):
        assert norm_email("John.Doe@Gmail.com") == "johndoe@gmail.com"

    def test_removes_plus_suffix(self):
        assert norm_email("john+spam@gmail.com") == "john@gmail.com"

    def test_removes_dots_in_gmail(self):
        assert norm_email("j.o.h.n@gmail.com") == "john@gmail.com"

    def test_preserves_dots_in_non_gmail(self):
        assert norm_email("john.doe@company.com") == "john.doe@company.com"

    def test_strips_whitespace(self):
        assert norm_email("  john@gmail.com  ") == "john@gmail.com"

    def test_none_input(self):
        assert norm_email(None) is None

    def test_empty_string(self):
        assert norm_email("") is None


class TestNormPhone:
    """Tests for phone normalization."""

    def test_removes_formatting(self):
        assert norm_phone("(555) 123-4567") == "5551234567"

    def test_removes_country_code(self):
        assert norm_phone("+1-555-123-4567") == "5551234567"

    def test_digits_only(self):
        assert norm_phone("555.123.4567") == "5551234567"

    def test_strips_whitespace(self):
        assert norm_phone("  555 123 4567  ") == "5551234567"

    def test_none_input(self):
        assert norm_phone(None) is None

    def test_empty_string(self):
        assert norm_phone("") is None


class TestNormName:
    """Tests for name normalization."""

    def test_lowercase(self):
        assert norm_name("JOHN DOE") == "john doe"

    def test_collapses_whitespace(self):
        assert norm_name("  John    Doe  ") == "john doe"

    def test_none_input(self):
        assert norm_name(None) is None

    def test_empty_string(self):
        assert norm_name("") is None


class TestNormAddress:
    """Tests for address normalization."""

    def test_lowercase(self):
        # norm_address lowercases but may not expand abbreviations
        result = norm_address("123 MAIN ST")
        assert result.startswith("123 main")

    def test_none_input(self):
        assert norm_address(None) is None


class TestFsa:
    """Tests for FSA (postal code prefix) extraction."""

    def test_canadian_postal(self):
        assert fsa("M5V 3A8") == "M5V"

    def test_us_zip(self):
        assert fsa("10001") == "100"

    def test_us_zip_plus4(self):
        assert fsa("10001-1234") == "100"

    def test_none_input(self):
        assert fsa(None) is None
