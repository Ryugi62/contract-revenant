import argparse
import sys
from pathlib import Path

from .adapters.fs_source import load_from_dirs
from .adapters.git_source import list_commits, load_snapshot, GitError
from .adapters.test_discovery import discover_test_files, git_file_times
from .adapters.kiro_specs import load_kiro_contracts
from .application.drift import CommitResult, render_bar, render_csv
from .application.kiro_citation import expand_pbt_tags
from .application.report import render
from .domain.audit import audit
from .domain.model import TestFile


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="revenant", description="계약(SPEC) 유령 인용·검증 만료 감사")
    ap.add_argument("specs", help="SPEC-*.md가 있는 폴더")
    ap.add_argument("tests", help="test_*.py가 있는 폴더")
    ap.add_argument("--git", metavar="REPO", help="수정 시각을 파일 mtime 대신 이 git 레포의 마지막 커밋 시각으로")
    ap.add_argument("--loose", action="store_true", help="인용을 단순 부분 문자열로 판정")
    ap.add_argument("--spec-depth", type=int, default=None, help="SPEC 탐색 깊이 상한")
    ap.add_argument("--list", action="store_true", help="유령·만료 계약 이름도 출력")
    a = ap.parse_args(argv)
    for d in (a.specs, a.tests):
        if not Path(d).is_dir():
            print("폴더 없음: %s" % d, file=sys.stderr)
            return 2
    contracts, tests = load_from_dirs(Path(a.specs), Path(a.tests),
                                      Path(a.git) if a.git else None, a.spec_depth)
    rep = audit(contracts, tests, loose=a.loose)
    print(render(rep))
    if a.list:
        print("\n[유령 인용]\n" + "\n".join(rep.ghost_names))
        print("\n[만료]\n" + "\n".join(rep.expired_names))
    return 0


def drift_curve_main(argv=None) -> int:
    """drift-curve 서브커맨드: 커밋 이력을 순회하며 유령·만료 추이를 출력."""
    ap = argparse.ArgumentParser(
        prog="revenant drift-curve",
        description="커밋별 유령 인용·만료 추이(표류 곡선)를 CSV로 출력",
    )
    ap.add_argument("specs", help="SPEC-*.md 가 있는 서브디렉터리 (레포 기준 상대 경로)")
    ap.add_argument("tests", help="test_*.py 가 있는 서브디렉터리 (레포 기준 상대 경로)")
    ap.add_argument("--repo", default=".", metavar="REPO", help="git 레포 루트 (기본값: 현재 디렉터리)")
    ap.add_argument("--commits", type=int, default=10, metavar="N", help="분석할 최근 커밋 수 (기본값: 10)")
    ap.add_argument("--out", metavar="FILE", help="CSV 저장 경로 (없으면 stdout)")
    ap.add_argument("--loose", action="store_true", help="인용을 단순 부분 문자열로 판정")
    a = ap.parse_args(argv)

    repo = Path(a.repo).resolve()
    specs_path = repo / a.specs
    tests_path = repo / a.tests

    for label, p in [("specs 경로", specs_path), ("tests 경로", tests_path)]:
        if not p.is_dir():
            print(f"{label} 없음: {p}", file=sys.stderr)
            return 2

    try:
        commits = list_commits(repo, n=a.commits)
    except GitError as e:
        print(f"GitError: {e}", file=sys.stderr)
        return 1

    results = []
    for commit_hash, commit_epoch in commits:
        try:
            contracts, tests = load_snapshot(repo, commit_hash, a.specs, a.tests, loose=a.loose)
        except GitError:
            contracts, tests = [], []
        rep = audit(contracts, tests, loose=a.loose)
        results.append(CommitResult(
            commit_hash=commit_hash,
            commit_epoch=commit_epoch,
            ghost_count=rep.ghost_count,
            expired_count=rep.expired_count,
        ))

    # 막대 차트 → stderr
    print(render_bar(results), file=sys.stderr)

    # CSV → 파일 또는 stdout
    csv_text = render_csv(results)
    if a.out:
        Path(a.out).write_text(csv_text, encoding="utf-8")
    else:
        print(csv_text)

    return 0


def kiro_main(argv=None) -> int:
    """kiro sub-command: audit .kiro/specs/*/requirements.md acceptance criteria coverage."""
    ap = argparse.ArgumentParser(
        prog="revenant kiro",
        description="Audit .kiro/specs acceptance criteria for ghost and expired coverage",
    )
    ap.add_argument("repo", help="Repository root path")
    ap.add_argument("--tests", nargs="+", metavar="DIR", help="Test directories (default: auto-discover)")
    ap.add_argument("--loose", action="store_true", help="Use substring matching instead of word boundaries")
    ap.add_argument("--list", action="store_true", help="Print ghost/expired contract names")
    ap.add_argument("--max-ghost-pct", type=float, default=None, metavar="P",
                    help="Exit 1 if ghost%% > P (CI gate)")
    a = ap.parse_args(argv)

    repo = Path(a.repo).resolve()
    if not repo.is_dir():
        print(f"Repository path not found: {repo}", file=sys.stderr)
        return 2

    specs_dir = repo / ".kiro" / "specs"
    if not specs_dir.is_dir():
        print(f".kiro/specs directory not found: {specs_dir}", file=sys.stderr)
        return 2

    # Determine test files: explicit --tests dirs, else auto-discover across the whole repo
    if a.tests:
        test_roots = [Path(d) for d in a.tests]
        for tr in test_roots:
            if not tr.is_dir():
                print(f"Test directory not found: {tr}", file=sys.stderr)
                return 2
        test_paths = [p for tr in test_roots for p in discover_test_files(tr.resolve())
                      ] or [p for tr in test_roots for p in tr.rglob("*") if p.is_file()]
    else:
        test_paths = discover_test_files(repo)
    commit_times = git_file_times(repo)

    # Load contracts from .kiro/specs/*/requirements.md
    contracts = load_kiro_contracts(specs_dir, repo=repo)

    # Extract feature names for PBT tag expansion
    features = set()
    for c in contracts:
        if "#" in c.name:
            features.add(c.name.split("#")[0])

    # Load test files (changed_at = last commit time when tracked by git, else mtime)
    tests: list[TestFile] = []
    for p in test_paths:
        try:
            text = p.read_text(encoding="utf-8", errors="ignore")
            rel = str(p.resolve().relative_to(repo)) if str(p.resolve()).startswith(str(repo)) else str(p)
            when = commit_times.get(rel) or p.stat().st_mtime
            tests.append(TestFile(name=str(p), text=text, changed_at=when))
        except OSError:
            pass

    # Expand PBT tags
    tests = [expand_pbt_tags(list(features), t) for t in tests]

    # Audit
    rep = audit(contracts, tests, loose=a.loose)

    # Format output: first line must be "G of N acceptance criteria are ghosts (P%)"
    total = rep.total
    ghosts = rep.ghost_count
    pct = (100.0 * ghosts / total) if total else 0.0
    print(f"{ghosts} of {total} acceptance criteria are ghosts ({pct:.1f}%)")

    if a.list:
        print("\n[Ghost citations]")
        for name in rep.ghost_names:
            print(name)
        print("\n[Expired]")
        for name in rep.expired_names:
            print(name)

    # CI gate: exit 1 if ghost% > max_ghost_pct
    if a.max_ghost_pct is not None and pct > a.max_ghost_pct:
        return 1
    return 0


def haunt_main(argv=None) -> int:
    """haunt sub-command: generate self-contained HTML audit report."""
    ap = argparse.ArgumentParser(
        prog="revenant haunt",
        description="Generate a self-contained HTML audit report with drift visualization",
    )
    ap.add_argument("repo", help="Repository root path")
    ap.add_argument("--out", required=True, metavar="PATH", help="Output HTML file path")
    ap.add_argument(
        "--commits", type=int, default=10, metavar="N",
        help="Number of commits for drift curve (default: 10)",
    )
    ap.add_argument("--loose", action="store_true", help="Use substring matching instead of word boundaries")
    a = ap.parse_args(argv)

    repo = Path(a.repo).resolve()
    if not repo.is_dir():
        print(f"Repository path not found: {repo}", file=sys.stderr)
        return 2

    try:
        from .adapters.haunt_data import HauntAdapter
        adapter = HauntAdapter(repo)
        data = adapter.load_haunt_data(commits=a.commits, loose=a.loose)
    except Exception as e:
        print(f"Error loading audit data: {e}", file=sys.stderr)
        return 1

    from .application.haunt import render_haunt_report
    html = render_haunt_report(data)

    out_path = Path(a.out)
    try:
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(html, encoding="utf-8")
    except Exception as e:
        print(f"Error writing output file: {e}", file=sys.stderr)
        return 1

    return 0


def report_main(argv=None) -> int:
    """report 서브커맨드: 감사 1회를 자족형 HTML 한 장으로 (.kiro/specs/html-report)."""
    import datetime
    from .application.html_report import headline, parse_drift_csv, redact, render_html

    ap = argparse.ArgumentParser(prog="revenant report", description="Write the audit as one self-contained HTML page")
    ap.add_argument("specs", help="folder with SPEC-*.md")
    ap.add_argument("tests", help="folder with test_*.py")
    ap.add_argument("--out", required=True, metavar="FILE", help="HTML file to write")
    ap.add_argument("--git", metavar="REPO", help="use last git commit time instead of file mtime")
    ap.add_argument("--loose", action="store_true", help="plain substring citation")
    ap.add_argument("--spec-depth", type=int, default=None, help="max spec search depth")
    ap.add_argument("--drift-csv", metavar="CSV", help="CSV written by `revenant drift-curve`")
    ap.add_argument("--title", default="Contract Revenant report", help="page title")
    ap.add_argument("--redact", action="store_true", help="replace contract names with contract-NNN")
    a = ap.parse_args(argv)
    for d in (a.specs, a.tests):
        if not Path(d).is_dir():
            print("folder not found: %s" % d, file=sys.stderr)
            return 2
    contracts, tests = load_from_dirs(Path(a.specs), Path(a.tests),
                                      Path(a.git) if a.git else None, a.spec_depth)
    rep = audit(contracts, tests, loose=a.loose)
    if a.redact:
        rep = redact(rep)
    rows = parse_drift_csv(Path(a.drift_csv).read_text(encoding="utf-8")) if a.drift_csv else None
    stamp = datetime.datetime.now().astimezone().strftime("%Y-%m-%d %H:%M %Z")
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(render_html(rep, a.title, rows, generated_at=stamp), encoding="utf-8")
    print(headline(rep))
    return 0
