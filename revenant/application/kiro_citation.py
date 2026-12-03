"""Pure application-layer logic for expanding Kiro PBT citation tags into TestFile text.

No os, subprocess, pathlib, or file-system imports allowed.
"""
import re
from typing import List, Optional

from ..domain.model import TestFile

# Matches: "# Feature: <name>" optionally followed by ", Property N" etc.
_FEATURE_RE = re.compile(r"#\s*Feature:\s*([A-Za-z0-9_-]+)", re.MULTILINE)

# Matches: "# Validates: Requirements 1.1, 2.3, ..." extracting each dotted id
_VALIDATES_RE = re.compile(r"#\s*Validates:\s*Requirements\s+([\d.,\s]+)", re.MULTILINE)

# Individual id within a validates list
_ID_RE = re.compile(r"\d+\.\d+")


def _parse_pbt_feature(text: str) -> Optional[str]:
    """Extract feature name from '# Feature: <name>' line (first match)."""
    m = _FEATURE_RE.search(text)
    return m.group(1) if m else None


def _parse_pbt_validates(text: str) -> List[str]:
    """Extract all criterion ids from '# Validates: Requirements x.y, x.z' lines."""
    ids: List[str] = []
    for m in _VALIDATES_RE.finditer(text):
        ids.extend(_ID_RE.findall(m.group(1)))
    return ids


def expand_pbt_tags(features: List[str], test: TestFile) -> TestFile:
    """Append synthetic <feature>#<id> tokens to test.text if the PBT tags match a known feature.

    Returns a new (frozen) TestFile; does not mutate the original.
    """
    feature_in_test = _parse_pbt_feature(test.text)
    if feature_in_test is None or feature_in_test not in features:
        return test

    ids = _parse_pbt_validates(test.text)
    if not ids:
        return test

    tokens = " ".join(f"{feature_in_test}#{cid}" for cid in ids)
    new_text = test.text + f"\n# kiro-citations: {tokens}\n"
    return TestFile(name=test.name, text=new_text, changed_at=test.changed_at)
