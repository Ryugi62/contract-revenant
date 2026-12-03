import pathlib
import re

FORBIDDEN = re.compile(r"^\s*(import|from)\s+(os|subprocess|pathlib|socket|shutil|urllib|requests|revenant\.(adapters|application))\b", re.M)

# application 계층에서 금지된 I/O 관련 import (io, git 포함)
APP_FORBIDDEN = re.compile(
    r"^\s*(import|from)\s+(os|subprocess|pathlib|socket|shutil|urllib|requests|io)\b", re.M
)


def test_domain_purity():
    root = pathlib.Path(__file__).parent.parent / "revenant" / "domain"
    bad = [p.name for p in root.glob("*.py") if FORBIDDEN.search(p.read_text())]
    assert bad == []


def test_application_does_not_import_adapters():
    root = pathlib.Path(__file__).parent.parent / "revenant" / "application"
    bad = [p.name for p in root.glob("*.py") if re.search(r"revenant\.adapters", p.read_text())]
    assert bad == []


def test_drift_application_purity():
    """drift.py 는 os·subprocess·pathlib·io·git import 0건이어야 한다."""
    drift_py = pathlib.Path(__file__).parent.parent / "revenant" / "application" / "drift.py"
    assert drift_py.exists(), "drift.py 없음"
    text = drift_py.read_text()
    matches = APP_FORBIDDEN.findall(text)
    assert matches == [], f"금지된 import 발견: {matches}"
