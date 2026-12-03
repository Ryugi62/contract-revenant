import os
import subprocess
import sys
import pathlib

from revenant.adapters.fs_source import load_from_dirs
from revenant.cli import main

REPO = pathlib.Path(__file__).parent.parent


def _mk(tmp_path):
    (tmp_path / "specs").mkdir()
    (tmp_path / "tests").mkdir()
    a = tmp_path / "specs" / "SPEC-a.md"
    b = tmp_path / "specs" / "SPEC-b.md"
    a.write_text("a"); b.write_text("b")
    t = tmp_path / "tests" / "test_one.py"
    t.write_text("# SPEC-a\n")
    os.utime(a, (1000, 1000)); os.utime(b, (1000, 1000)); os.utime(t, (500, 500))
    return tmp_path


def test_load_from_dirs_reads_names_and_mtime(tmp_path):
    root = _mk(tmp_path)
    cs, ts = load_from_dirs(root / "specs", root / "tests")
    assert sorted(c.name for c in cs) == ["SPEC-a", "SPEC-b"]
    assert [t.name for t in ts] == ["test_one.py"] and ts[0].changed_at == 500


def test_cli_prints_counts(tmp_path, capsys):
    root = _mk(tmp_path)
    code = main([str(root / "specs"), str(root / "tests")])
    out = capsys.readouterr().out
    assert code == 0
    assert "Ghost citations: 1" in out and "Expired: 1" in out and "Contracts: 2" in out


def test_cli_missing_dir_exit_2(tmp_path, capsys):
    assert main([str(tmp_path / "nope"), str(tmp_path)]) == 2


def test_cli_module_runs():
    r = subprocess.run([sys.executable, "-m", "revenant", "--help"], cwd=REPO,
                       capture_output=True, text=True)
    assert r.returncode == 0 and "specs" in r.stdout
