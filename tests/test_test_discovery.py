"""Test discovery across real-world layouts (monorepos, colocated TS tests).

Feature: kiro-spec-audit
Validates: Requirements 4.1, 2.4
"""
import subprocess
from revenant.adapters.test_discovery import discover_test_files, git_file_times


def _touch(root, rel, text="x"):
    p = root / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text)
    return p


def test_finds_colocated_and_nested_tests_and_skips_vendor(tmp_path):
    for rel in ["src/a/__tests__/x.test.ts", "backend/tests/test_y.py", "web/foo.spec.tsx",
                "pkg/util_test.py", "frontend/src/thing.test.jsx"]:
        _touch(tmp_path, rel)
    for rel in ["node_modules/lib/z.test.js", "dist/a.test.js", ".git/x.test.js",
                "src/app.ts", "README.md", ".venv/lib/test_q.py"]:
        _touch(tmp_path, rel)
    found = sorted(str(p.relative_to(tmp_path)) for p in discover_test_files(tmp_path))
    assert found == ["backend/tests/test_y.py", "frontend/src/thing.test.jsx",
                     "pkg/util_test.py", "src/a/__tests__/x.test.ts", "web/foo.spec.tsx"]


def test_git_file_times_uses_last_commit_time(tmp_path):
    g = lambda *a, env=None: subprocess.run(["git", *a], cwd=tmp_path, check=True,
                                            capture_output=True, env=env)
    g("init", "-q")
    _touch(tmp_path, "tests/test_a.py")
    import os
    env = dict(os.environ, GIT_AUTHOR_DATE="2020-01-01T00:00:00Z",
               GIT_COMMITTER_DATE="2020-01-01T00:00:00Z",
               GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@t", GIT_COMMITTER_NAME="t",
               GIT_COMMITTER_EMAIL="t@t")
    g("add", "-A", env=env)
    g("commit", "-qm", "a", env=env)
    times = git_file_times(tmp_path)
    assert times["tests/test_a.py"] == 1577836800


def test_git_file_times_empty_outside_git(tmp_path):
    assert git_file_times(tmp_path) == {}
