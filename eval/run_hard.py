"""Score claimcheck on the hand-written hard cases (see hard_cases.py). Prints every miss."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from claimcheck import check
from hard_cases import CASES


def evaluate(verbose=True, semantic=False):
    tp = fp = fn = tn = type_ok = 0
    om_tp = om_fp = om_fn = 0
    rows = []
    for c in CASES:
        rep = check(c["source"], c["summary"], semantic=semantic)
        for sub, want in c["expect"]:
            hits = [cl for cl in rep["claims"] if sub.lower() in cl["text"].lower()]
            assert len(hits) == 1, (c["name"], sub, len(hits))
            cl = hits[0]
            flagged = cl["verdict"] in ("unsupported", "contradicted")
            types = {i["type"] for i in cl["issues"]}
            err = want != "clean"
            tp += err and flagged; fn += err and not flagged; fp += (not err) and flagged; tn += (not err) and not flagged
            if err and flagged and want in types:
                type_ok += 1
            status = "ok" if err == flagged else ("MISSED" if err else "FALSE+")
            if status != "ok" or (err and want not in types):
                rows.append((c["name"], status if status != "ok" else "WRONG-TYPE", want, cl["text"], sorted(types)))
        got = {(o["category"], o["item"]) for o in rep["omissions"] if o["category"] != "follow-up"}
        want = set(c["omissions"])
        om_tp += len(got & want); om_fp += len(got - want); om_fn += len(want - got)
        for m in want - got:
            rows.append((c["name"], "OMISSION-MISSED", "", f"{m}", []))
        for m in got - want:
            rows.append((c["name"], "OMISSION-FALSE+", "", f"{m}", []))
    errs = tp + fn
    res = {"claims": tp + fp + fn + tn, "errors": errs, "detected": tp, "missed": fn, "false_positives": fp,
           "clean_claims": fp + tn, "type_correct_of_detected": type_ok,
           "omissions": {"found": om_tp, "missed": om_fn, "false_positive": om_fp}}
    if verbose:
        print(json.dumps(res, indent=2))
        for r in rows:
            print(f"  [{r[1]}] {r[0]} | expected {r[2] or '-'} | {r[3]} | got {r[4]}")
    return res


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--semantic", action="store_true", help="enable the optional NLI layer")
    evaluate(semantic=ap.parse_args().semantic)
