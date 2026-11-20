import argparse
import sys
from pathlib import Path

from .adapters.fs_source import load_from_dirs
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
