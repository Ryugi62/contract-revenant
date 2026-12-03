import argparse
import sys
from pathlib import Path

from .adapters.fs_source import load_from_dirs
from .adapters.git_source import list_commits, load_snapshot, GitError
from .application.drift import CommitResult, render_bar, render_csv
from .application.report import render
from .domain.audit import audit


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
