"""Tests for .kiro/specs/*/requirements.md contract extraction."""
import tempfile
from pathlib import Path

from revenant.adapters.kiro_specs import load_kiro_contracts


def test_format_a_extraction():
    """Format-A: flat `1.1 WHEN ...` lines produce contracts feature#1.1, feature#1.2, etc."""
    with tempfile.TemporaryDirectory() as td:
        specs_dir = Path(td)
        feature_dir = specs_dir / "my-feature"
        feature_dir.mkdir()
        req_file = feature_dir / "requirements.md"
        req_file.write_text(
            "# Requirements\n"
            "1.1 WHEN user clicks, THE SYSTEM SHALL respond.\n"
            "1.2 IF data is missing, THE SYSTEM SHALL raise error.\n"
            "Some text without pattern.\n"
            "2.1 THE SYSTEM SHALL log all actions.\n"
        )
        contracts = load_kiro_contracts(specs_dir)
        names = [c.name for c in contracts]
        assert "my-feature#1.1" in names
        assert "my-feature#1.2" in names
        assert "my-feature#2.1" in names
        assert len(contracts) == 3


def test_format_b_extraction():
    """Format-B: `### Requirement 2` heading + numbered list produces feature#2.1, feature#2.2."""
    with tempfile.TemporaryDirectory() as td:
        specs_dir = Path(td)
        feature_dir = specs_dir / "another-feature"
        feature_dir.mkdir()
        req_file = feature_dir / "requirements.md"
        req_file.write_text(
            "# Requirements\n"
            "### Requirement 2\n"
            "1. WHEN user logs in, THE SYSTEM SHALL authenticate.\n"
            "2. IF password is wrong, THE SYSTEM SHALL reject.\n"
        )
        contracts = load_kiro_contracts(specs_dir)
        names = [c.name for c in contracts]
        assert "another-feature#2.1" in names
        assert "another-feature#2.2" in names
        assert len(contracts) == 2


def test_mixed_formats():
    """Both Format-A and Format-B in one file; no double-counting."""
    with tempfile.TemporaryDirectory() as td:
        specs_dir = Path(td)
        feature_dir = specs_dir / "mixed"
        feature_dir.mkdir()
        req_file = feature_dir / "requirements.md"
        req_file.write_text(
            "# Requirements\n"
            "1.1 WHEN first line, do A.\n"
            "### Requirement 2\n"
            "1. IF second line, do B.\n"
            "2. THE SYSTEM SHALL do C.\n"
            "3.1 WHEN third line, do D.\n"
        )
        contracts = load_kiro_contracts(specs_dir)
        names = [c.name for c in contracts]
        assert "mixed#1.1" in names
        assert "mixed#2.1" in names
        assert "mixed#2.2" in names
        assert "mixed#3.1" in names
        assert len(contracts) == 4


def test_empty_specs_directory():
    """Empty specs directory returns [] with no error."""
    with tempfile.TemporaryDirectory() as td:
        specs_dir = Path(td)
        contracts = load_kiro_contracts(specs_dir)
        assert contracts == []


def test_changed_at_fallback_no_git():
    """When no git repo is detected, changed_at equals file mtime."""
    with tempfile.TemporaryDirectory() as td:
        specs_dir = Path(td)
        feature_dir = specs_dir / "nogit"
        feature_dir.mkdir()
        req_file = feature_dir / "requirements.md"
        req_file.write_text("1.1 WHEN test, do X.\n")
        expected_mtime = req_file.stat().st_mtime
        contracts = load_kiro_contracts(specs_dir, repo=None)
        assert len(contracts) == 1
        # Allow small floating-point tolerance
        assert abs(contracts[0].changed_at - expected_mtime) < 0.01


def test_format_b_with_colon_title():
    """Regression: '### Requirement N: Title' heading (Kiro canonical layout) is recognised.

    The haunted-report requirements.md uses exactly this layout:
        ### Requirement 1: CLI entry point

        **User Story:** ...

        #### Acceptance Criteria

        1. WHEN ...
        2. WHEN ...

    The parser must handle the colon-plus-title suffix and must skip the intervening
    User Story paragraph and the '#### Acceptance Criteria' sub-heading.
    """
    content = (
        "# Requirements Document\n"
        "\n"
        "## Requirements\n"
        "\n"
        "### Requirement 1: CLI entry point\n"
        "\n"
        "**User Story:** As a developer, I want to do something.\n"
        "\n"
        "#### Acceptance Criteria\n"
        "\n"
        "1. WHEN the user does X, THE SYSTEM SHALL do Y.\n"
        "2. WHEN the user does A, THE SYSTEM SHALL do B.\n"
        "3. IF something fails, THE SYSTEM SHALL report an error.\n"
        "\n"
        "### Requirement 2: Self-contained output\n"
        "\n"
        "**User Story:** As a developer, I want a self-contained file.\n"
        "\n"
        "#### Acceptance Criteria\n"
        "\n"
        "1. THE SYSTEM SHALL produce valid output.\n"
        "2. THE SYSTEM SHALL require no external dependencies.\n"
    )
    with tempfile.TemporaryDirectory() as td:
        specs_dir = Path(td)
        feature_dir = specs_dir / "my-feature"
        feature_dir.mkdir()
        (feature_dir / "requirements.md").write_text(content)
        contracts = load_kiro_contracts(specs_dir)
        names = {c.name for c in contracts}
        assert "my-feature#1.1" in names, f"Missing 1.1; got {names}"
        assert "my-feature#1.2" in names, f"Missing 1.2; got {names}"
        assert "my-feature#1.3" in names, f"Missing 1.3; got {names}"
        assert "my-feature#2.1" in names, f"Missing 2.1; got {names}"
        assert "my-feature#2.2" in names, f"Missing 2.2; got {names}"
        assert len(contracts) == 5, f"Expected 5, got {len(contracts)}: {names}"


def test_format_b_with_emdash_title():
    """'### Requirement N — Title' (em-dash variant used by kiro-spec-audit) is recognised."""
    content = (
        "# Requirements\n"
        "\n"
        "### Requirement 3 \u2014 Some title\n"
        "\n"
        "1. WHEN user clicks, THE SYSTEM SHALL respond.\n"
        "2. IF missing, THE SYSTEM SHALL raise.\n"
    )
    with tempfile.TemporaryDirectory() as td:
        specs_dir = Path(td)
        feature_dir = specs_dir / "em-feature"
        feature_dir.mkdir()
        (feature_dir / "requirements.md").write_text(content)
        contracts = load_kiro_contracts(specs_dir)
        names = {c.name for c in contracts}
        assert "em-feature#3.1" in names, f"Missing 3.1; got {names}"
        assert "em-feature#3.2" in names, f"Missing 3.2; got {names}"
        assert len(contracts) == 2, f"Expected 2, got {len(contracts)}: {names}"
