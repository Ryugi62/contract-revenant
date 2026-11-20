import pathlib
import re

FORBIDDEN = re.compile(r"^\s*(import|from)\s+(os|subprocess|pathlib|socket|shutil|urllib|requests|revenant\.(adapters|application))\b", re.M)


def test_domain_purity():
    root = pathlib.Path(__file__).parent.parent / "revenant" / "domain"
    bad = [p.name for p in root.glob("*.py") if FORBIDDEN.search(p.read_text())]
    assert bad == []


def test_application_does_not_import_adapters():
    root = pathlib.Path(__file__).parent.parent / "revenant" / "application"
    bad = [p.name for p in root.glob("*.py") if re.search(r"revenant\.adapters", p.read_text())]
    assert bad == []
