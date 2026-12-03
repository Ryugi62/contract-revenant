"""Kiro PBT tags written in any comment style (TS/JS JSDoc, markdown bold) must count.

Feature: kiro-spec-audit
Validates: Requirements 3.1, 3.3, 3.5
"""
from revenant.application.kiro_citation import expand_pbt_tags
from revenant.domain.model import TestFile
from revenant.domain.audit import audit
from revenant.domain.model import Contract


def _cites(text, features=("foo", "bar")):
    t = expand_pbt_tags(list(features), TestFile(name="t", text=text, changed_at=0))
    rep = audit([Contract(name=f"{f}#{i}", changed_at=0) for f in features
                 for i in ("1.1", "1.2", "1.3", "2.1")], [t])
    return sorted(set(c for f in features for i in ("1.1", "1.2", "1.3", "2.1")
                      for c in [f"{f}#{i}"] if c not in rep.ghost_names))


def test_jsdoc_bold_tags_in_typescript():
    text = """
    /**
     * **Feature: foo, Property 1: round trip**
     * **Validates: Requirements 1.2, 1.3**
     */
    it('round trips', () => {});
    """
    assert _cites(text) == ["foo#1.2", "foo#1.3"]


def test_line_comment_tags():
    assert _cites("// Feature: bar, Property 2\n// Validates: Requirements 2.1\n") == ["bar#2.1"]


def test_each_validates_pairs_with_nearest_preceding_feature():
    text = ("# Feature: foo, Property 1\n# Validates: Requirements 1.1\n"
            "# Feature: bar, Property 2\n# Validates: Requirements 1.2\n")
    assert _cites(text) == ["bar#1.2", "foo#1.1"]


def test_validates_without_any_feature_cites_nothing():
    assert _cites("// Validates: Requirements 1.1\n") == []


def test_unknown_feature_cites_nothing():
    assert _cites("// Feature: zzz\n// Validates: Requirements 1.1\n") == []


def test_tags_on_consecutive_plain_lines_in_a_docstring():
    assert _cites('"""\nFeature: foo\nValidates: Requirements 1.1\n"""') == ["foo#1.1"]
