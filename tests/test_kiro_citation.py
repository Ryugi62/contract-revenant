"""Tests for PBT-tag citation expansion in application/kiro_citation.py."""
from revenant.application.kiro_citation import expand_pbt_tags
from revenant.domain.model import TestFile


def _make_test(text: str, name: str = "test_foo.py") -> TestFile:
    return TestFile(name=name, text=text, changed_at=0.0)


def test_rule_a_single_id():
    """Feature: feat + Validates: Requirements 1.1 produces synthetic token feat#1.1 in expanded text."""
    test = _make_test(
        "# Feature: feat\n"
        "# Validates: Requirements 1.1\n"
        "def test_something(): pass\n"
    )
    expanded = expand_pbt_tags(features=["feat"], test=test)
    assert "feat#1.1" in expanded.text


def test_rule_a_multi_id():
    """Validates: Requirements 1.1, 1.2 produces both tokens feat#1.1 and feat#1.2."""
    test = _make_test(
        "# Feature: feat\n"
        "# Validates: Requirements 1.1, 1.2\n"
        "def test_something(): pass\n"
    )
    expanded = expand_pbt_tags(features=["feat"], test=test)
    assert "feat#1.1" in expanded.text
    assert "feat#1.2" in expanded.text


def test_rule_b_explicit_citation_noop():
    """Explicit feat#1.1 in text is already citable without expansion (no-op check)."""
    text = "def test_foo(): assert feat_contract  # cites feat#1.1\n"
    test = _make_test(text)
    expanded = expand_pbt_tags(features=["feat"], test=test)
    # The explicit citation must still be present (not stripped)
    assert "feat#1.1" in expanded.text


def test_no_false_citation():
    """Feature: feat + Validates: Requirements 1.10 does NOT produce token feat#1.1."""
    test = _make_test(
        "# Feature: feat\n"
        "# Validates: Requirements 1.10\n"
        "def test_something(): pass\n"
    )
    expanded = expand_pbt_tags(features=["feat"], test=test)
    assert "feat#1.10" in expanded.text
    # Must not introduce feat#1.1 as a word-boundary-safe token
    assert "feat#1.1 " not in expanded.text
    # Also must not appear as feat#1.1 followed by end-of-string or non-digit
    import re
    assert not re.search(r"feat#1\.1(?!\d)", expanded.text.replace("feat#1.10", ""))


def test_unknown_feature_produces_nothing():
    """Validates: Requirements 1.1 without matching Feature: line produces nothing extra."""
    test = _make_test(
        "# Validates: Requirements 1.1\n"
        "def test_something(): pass\n"
    )
    # No Feature: line in text, so no expansion
    expanded = expand_pbt_tags(features=["some-other-feature"], test=test)
    assert "some-other-feature#1.1" not in expanded.text
