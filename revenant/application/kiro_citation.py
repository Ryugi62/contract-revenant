"""Pure application-layer logic for expanding Kiro PBT citation tags into TestFile text.

No os, subprocess, pathlib, or file-system imports allowed.
"""
import re
from typing import List, Optional

from ..domain.model import TestFile

# Kiro PBT tags in any comment style: "# Feature: x", "// Feature: x", " * **Feature: x, Property 1**"
_TAG_RE = re.compile(r"(Feature|Validates):[ \t]*(?:\*\*)?[ \t]*(?:Requirements[ \t]+)?([A-Za-z0-9_.,\t -]+)")
_FEATURE_NAME_RE = re.compile(r"[A-Za-z0-9_-]+")

# Individual id within a validates list
_ID_RE = re.compile(r"\d+\.\d+")


def _tag_pairs(text: str) -> List[tuple]:
    """(feature, [ids]) pairs: each Validates tag binds to the nearest preceding Feature tag."""
    pairs: List[tuple] = []
    feature: Optional[str] = None
    for m in _TAG_RE.finditer(text):
        kind, body = m.group(1), m.group(2)
        if kind == "Feature":
            fm = _FEATURE_NAME_RE.match(body.strip())
            feature = fm.group(0) if fm else None
        elif feature is not None:
            pairs.append((feature, _ID_RE.findall(body.split("\n")[0])))
    return pairs


def _parse_pbt_feature(text: str) -> Optional[str]:
    """First feature name named by a Feature tag (any comment style)."""
    for m in _TAG_RE.finditer(text):
        if m.group(1) == "Feature":
            fm = _FEATURE_NAME_RE.match(m.group(2).strip())
            return fm.group(0) if fm else None
    return None


def _parse_pbt_validates(text: str) -> List[str]:
    """All criterion ids named by Validates tags."""
    ids: List[str] = []
    for m in _TAG_RE.finditer(text):
        if m.group(1) == "Validates":
            ids.extend(_ID_RE.findall(m.group(2).split("\n")[0]))
    return ids


def expand_pbt_tags(features: List[str], test: TestFile) -> TestFile:
    """Append synthetic <feature>#<id> tokens to test.text if the PBT tags match a known feature.

    Returns a new (frozen) TestFile; does not mutate the original.
    """
    known = set(features)
    tokens = [f"{f}#{cid}" for f, ids in _tag_pairs(test.text) if f in known for cid in ids]
    if not tokens:
        return test
    new_text = test.text + f"\n# kiro-citations: {' '.join(tokens)}\n"
    return TestFile(name=test.name, text=new_text, changed_at=test.changed_at)
