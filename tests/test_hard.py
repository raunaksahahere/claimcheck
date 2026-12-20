import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "eval"))
from run_hard import evaluate  # noqa: E402


def test_hard_set_regression_floor():
    r = evaluate(verbose=False)  # rules only (semantic layer off)
    assert r["false_positives"] <= 1          # clean claims must not be flagged
    assert r["detected"] >= 17 and r["missed"] <= 2  # two known semantic misses are documented in README
    assert r["omissions"]["false_positive"] == 0
