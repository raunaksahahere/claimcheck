import sys
from pathlib import Path

import pytest

import claimcheck.semantic as sem
from claimcheck import check
from claimcheck.semantic import NLIResult, semantic_issue

sys.path.insert(0, str(Path(__file__).parent.parent / "eval"))
from hard_cases import CASES  # noqa: E402

SRC = "Hospital Course: Apixaban 5 mg BID was started. Aspirin was discontinued. No chest pain."
BAD = "Aspirin was continued."          # rules: contradicted MEDICATION
GOOD = "Apixaban 5 mg BID was started."  # rules: supported


class Fake:
    model_name = "fake"

    def __init__(self, label, score=1.0):
        self.res = NLIResult(label, score, {"entailment": 0, "contradiction": 0, "neutral": 0, label: score})

    def judge(self, claim, evidence):
        return self.res


def _use(monkeypatch, v):
    monkeypatch.setattr(sem, "get_verifier", lambda: (v, None))


def _case(name):
    return next(c for c in CASES if c["name"].startswith(name))


def _claim(rep, sub):
    return next(c for c in rep["claims"] if sub in c["text"])


def test_off_by_default_and_report_says_so():
    r = check(SRC, GOOD)
    assert r["semantic"] == {"requested": False, "active": False, "model": None, "notice": None}


def test_fallback_when_model_missing(monkeypatch):
    monkeypatch.setenv("CLAIMCHECK_NLI_MODEL", "/nonexistent/claimcheck-model")
    sem._CACHE.clear()
    rules = check(SRC, GOOD + " " + BAD)
    r = check(SRC, GOOD + " " + BAD, semantic=True)     # must not raise
    assert r["semantic"]["requested"] and not r["semantic"]["active"]
    assert "rules-only" in r["semantic"]["notice"]
    assert [c["verdict"] for c in r["claims"]] == [c["verdict"] for c in rules["claims"]]
    sem._CACHE.clear()


def test_fallback_when_dependency_missing(monkeypatch):
    monkeypatch.setitem(sys.modules, "onnxruntime", None)   # makes `import onnxruntime` raise ImportError
    sem._CACHE.clear()
    r = check(SRC, GOOD, semantic=True)
    assert not r["semantic"]["active"] and "not installed" in r["semantic"]["notice"]
    sem._CACHE.clear()


@pytest.mark.parametrize("label", ["entailment", "neutral", "contradiction"])
def test_never_overrides_rules_contradiction(monkeypatch, label):
    _use(monkeypatch, Fake(label))
    c = _claim(check(SRC, BAD, semantic=True), "Aspirin")
    plain = _claim(check(SRC, BAD), "Aspirin")
    assert c["verdict"] == "contradicted"
    assert c["issues"] == plain["issues"]               # untouched: no SEMANTIC added, nothing removed


def test_semantic_contradiction_on_clean_claim(monkeypatch):
    _use(monkeypatch, Fake("contradiction", 0.999))
    c = _claim(check(SRC, GOOD, semantic=True), "Apixaban")
    assert c["verdict"] == "contradicted" and c["issues"][-1]["type"] == "SEMANTIC"


def test_entailment_adds_nothing(monkeypatch):
    _use(monkeypatch, Fake("entailment"))
    assert _claim(check(SRC, GOOD, semantic=True), "Apixaban")["verdict"] == "supported"


def test_thresholds(monkeypatch):
    assert semantic_issue(NLIResult("contradiction", 0.5, {})) is None
    assert semantic_issue(NLIResult("neutral", 0.9, {})) is None            # neutral needs a very high score
    assert semantic_issue(NLIResult("entailment", 1.0, {})) is None
    monkeypatch.setenv("CLAIMCHECK_NLI_NEUTRAL", "0.8")
    i = semantic_issue(NLIResult("neutral", 0.9, {}))
    assert i.type == "SEMANTIC" and i.kind == "unsupported"


# --- need the real model (pip install -e ".[semantic]" and a downloaded/cached model) ---
needs_model = pytest.mark.skipif(sem.get_verifier()[0] is None, reason="semantic model not available")


@needs_model
def test_known_miss_metformin_discontinued():
    c = _case("diabetic")
    r = check(c["source"], c["summary"], semantic=True)
    assert _claim(r, "discontinued permanently")["verdict"] == "contradicted"
    assert _claim(check(c["source"], c["summary"]), "discontinued permanently")["verdict"] == "supported"


@needs_model
def test_known_miss_inpatient_admission():
    c = _case("overdose")
    r = check(c["source"], c["summary"], semantic=True)
    assert _claim(r, "inpatient admission")["verdict"] == "contradicted"


@needs_model
def test_semantic_hard_set_no_false_alarms():
    from run_hard import evaluate
    r = evaluate(verbose=False, semantic=True)
    assert r["false_positives"] == 0 and r["detected"] >= 17


@needs_model
def test_heldout_semantic_cases_no_new_false_alarms():
    """Held-out meaning-level set (eval/semantic_cases.py): default thresholds must add no false alarm on claims
    the rules passed, and catch most of the errors the rules missed."""
    from calibrate import gather
    rows = [r for r in gather(sem.get_verifier()[0], 0, 21) if r["split"] == "heldout"]
    fa = sum(sem.semantic_issue(sem.NLIResult(r["label"], r["score"], {})) is not None for r in rows if not r["error"])
    gain = sum(sem.semantic_issue(sem.NLIResult(r["label"], r["score"], {})) is not None for r in rows if r["error"])
    assert fa == 0 and gain >= 5
