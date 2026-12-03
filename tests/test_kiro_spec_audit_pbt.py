"""Property-based tests for the kiro-spec-audit feature.

These three properties verify fundamental invariants of the audit() domain function.
"""
# Feature: kiro-spec-audit, Property 1
# Validates: Requirements 5.1
# Feature: kiro-spec-audit, Property 2
# Validates: Requirements 5.2
# Feature: kiro-spec-audit, Property 3
# Validates: Requirements 5.3

import re

from hypothesis import given, settings
from hypothesis import strategies as st

from revenant.domain.audit import audit
from revenant.domain.model import Contract, TestFile


contract_name = st.text(
    alphabet=st.characters(whitelist_categories=("Ll", "Lu", "Nd"), whitelist_characters="-_"),
    min_size=1,
    max_size=20,
).filter(lambda s: s.strip("-_"))

contract_strategy = st.builds(
    Contract,
    name=contract_name,
    changed_at=st.floats(min_value=0, max_value=1e10, allow_nan=False, allow_infinity=False),
)

test_strategy = st.builds(
    TestFile,
    name=st.just("test_foo.py"),
    text=st.text(max_size=200),
    changed_at=st.floats(min_value=0, max_value=1e10, allow_nan=False, allow_infinity=False),
)


# Feature: kiro-spec-audit, Property 1
# Validates: Requirements 5.1
@given(contracts=st.lists(contract_strategy, max_size=20), tests=st.lists(test_strategy, max_size=20))
@settings(max_examples=200)
def test_ghost_plus_verified_equals_total(contracts, tests):
    """ghost_count + verified_count == N for any random set of contracts and test files."""
    rep = audit(contracts, tests)
    assert rep.ghost_count + rep.verified_count == rep.total
    assert rep.total == len(contracts)


# Feature: kiro-spec-audit, Property 2
# Validates: Requirements 5.2
@given(contracts=st.lists(contract_strategy, max_size=20), tests=st.lists(test_strategy, max_size=20))
@settings(max_examples=200)
def test_expired_lte_verified(contracts, tests):
    """expired_count <= verified_count for any random set."""
    rep = audit(contracts, tests)
    assert rep.expired_count <= rep.verified_count


# Feature: kiro-spec-audit, Property 3
# Validates: Requirements 5.3
@given(
    feature=st.text(
        alphabet=st.characters(whitelist_categories=("Ll",), whitelist_characters="-"),
        min_size=3,
        max_size=10,
    ).filter(lambda s: s.strip("-")),
    major=st.integers(min_value=1, max_value=9),
    minor_short=st.integers(min_value=1, max_value=9),
)
@settings(max_examples=200)
def test_word_boundary_no_false_citation(feature, major, minor_short):
    """Word-boundary matching does not cite feature#M.N when only feature#M.N0 appears in a test."""
    short_id = f"{major}.{minor_short}"
    long_id = f"{major}.{minor_short}0"  # appending '0' makes it a different id

    contract = Contract(name=f"{feature}#{short_id}", changed_at=0.0)
    # Test file only mentions the longer id (e.g. feat#1.10, not feat#1.1)
    test_file = TestFile(
        name="test_boundary.py",
        text=f"def test_x(): pass  # cites {feature}#{long_id}\n",
        changed_at=1.0,
    )
    rep = audit([contract], [test_file], loose=False)
    # The short contract should NOT be cited by a test that only mentions the longer id
    assert rep.ghost_count == 1, (
        f"Expected {feature}#{short_id} to be a ghost when only {feature}#{long_id} is in test"
    )
