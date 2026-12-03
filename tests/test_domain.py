from revenant.domain.audit import audit
from revenant.domain.model import Contract, TestFile

DAY = 86400


def test_ghost_when_no_test_cites():
    r = audit([Contract("SPEC-a", 100)], [TestFile("test_x.py", "nothing", 200)])
    assert r.ghost_names == ["SPEC-a"] and r.ghost_count == 1 and r.verified_count == 0


def test_verified_not_expired_when_test_is_newer():
    r = audit([Contract("SPEC-a", 100)], [TestFile("t", "uses SPEC-a here", 200)])
    assert r.verified_count == 1 and r.expired_count == 0


def test_expired_when_contract_changed_after_test():
    r = audit([Contract("SPEC-a", 100 + 4 * DAY)], [TestFile("t", "SPEC-a", 100)])
    assert r.expired_count == 1 and r.expired_gaps_days == [4.0]


def test_boundary_prefix_name_is_not_cited():
    cs = [Contract("SPEC-foo", 1), Contract("SPEC-foo-bar", 1)]
    r = audit(cs, [TestFile("t", "see SPEC-foo-bar", 2)])
    assert r.ghost_names == ["SPEC-foo"]


def test_loose_mode_counts_prefix():
    cs = [Contract("SPEC-foo", 1), Contract("SPEC-foo-bar", 1)]
    r = audit(cs, [TestFile("t", "see SPEC-foo-bar", 2)], loose=True)
    assert r.ghost_count == 0


def test_latest_citing_test_decides_expiry():
    r = audit([Contract("SPEC-c", 150)],
              [TestFile("t1", "SPEC-c", 100), TestFile("t2", "SPEC-c", 200)])
    assert r.expired_count == 0


def test_empty_input():
    r = audit([], [])
    assert (r.total, r.ghost_count, r.verified_count, r.expired_count) == (0, 0, 0, 0)
    assert r.expired_gap_median_days is None


def test_invariants_ghost_plus_verified_is_total():
    cs = [Contract(f"SPEC-{i}", i) for i in range(5)]
    r = audit(cs, [TestFile("t", "SPEC-1 SPEC-3", 99)])
    assert r.ghost_count + r.verified_count == r.total == 5
    assert r.expired_count <= r.verified_count


def test_median_gap():
    cs = [Contract("SPEC-a", 2 * DAY), Contract("SPEC-b", 6 * DAY)]
    r = audit(cs, [TestFile("t", "SPEC-a SPEC-b", 0)])
    assert r.expired_gap_median_days == 4.0
# 훅 실구동 확인 2026-12-03
