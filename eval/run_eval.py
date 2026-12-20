"""Evaluate claimcheck on synthetic cases vs a lexical-overlap baseline.

    python eval/run_eval.py --n 1000 --seed 1
"""
from __future__ import annotations

import argparse
import json
import time
from collections import defaultdict
from pathlib import Path

from claimcheck import check
from claimcheck.data import generate_dataset
from claimcheck.text import content_stems, split_sentences
from claimcheck.verify import GENERIC, SourceIndex

TYPES = ["DOSE", "MEDICATION", "NUMERIC", "TEMPORAL", "NEGATION", "UNSUPPORTED_FACT"]


def baseline_flags(source: str, summary: str, thr: float = 0.8) -> list[bool]:
    idx = SourceIndex.build(source)
    flags = []
    for sp in split_sentences(summary):
        stems = [t for t in dict.fromkeys(content_stems(sp.text)) if t not in GENERIC]
        ev = {t for i, _ in idx.bm25.top(sp.text, 3) for t in content_stems(idx.sents[i].text)}
        cov = (sum(t in ev for t in stems) / len(stems)) if stems else 1.0
        flags.append(cov < thr)
    return flags


def prf(tp, fp, fn):
    p = tp / (tp + fp) if tp + fp else 0.0
    r = tp / (tp + fn) if tp + fn else 0.0
    return p, r, (2 * p * r / (p + r) if p + r else 0.0)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=1000)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--semantic", action="store_true", help="enable the optional NLI layer")
    ap.add_argument("--show-errors", type=int, default=0, help="print N misclassified claims")
    a = ap.parse_args()

    cases = generate_dataset(a.n, a.seed)
    tp = fp = fn = tn = 0
    btp = bfp = bfn = 0
    type_hit, type_tot = defaultdict(int), defaultdict(int)
    om_tp = om_fp = om_fn = 0
    misaligned = 0
    shown = 0
    t0 = time.time()
    for c in cases:
        rep = check(c["source"], c["summary"], semantic=a.semantic)
        gt = c["sentences"]
        if len(gt) != len(rep["claims"]):
            misaligned += 1
            continue
        base = baseline_flags(c["source"], c["summary"])
        for g, cl, bf in zip(gt, rep["claims"], base):
            err = g["label"] != "clean"
            pred = cl["verdict"] in ("unsupported", "contradicted")
            tp += err and pred; fp += (not err) and pred; fn += err and not pred; tn += (not err) and not pred
            btp += err and bf; bfp += (not err) and bf; bfn += err and not bf
            if err:
                type_tot[g["label"]] += 1
                type_hit[g["label"]] += g["label"] in {i["type"] for i in cl["issues"]}
            if a.show_errors and shown < a.show_errors and err != pred:
                shown += 1
                print(("MISSED " if err else "FALSE+ "), g["label"], "|", g["text"], "|", [i["detail"] for i in cl["issues"]])
        got = {(o["category"], o["item"]) for o in rep["omissions"] if o["category"] in ("medication", "allergy")}
        want = {(o["category"], o["item"]) for o in c["omitted"]}
        om_tp += len(got & want); om_fp += len(got - want); om_fn += len(want - got)
    p, r, f = prf(tp, fp, fn)
    bp, br, bf1 = prf(btp, bfp, bfn)
    op, orc, of = prf(om_tp, om_fp, om_fn)
    res = {
        "cases": a.n, "seed": a.seed, "semantic": a.semantic, "misaligned_cases_skipped": misaligned,
        "claims_evaluated": tp + fp + fn + tn,
        "claimcheck": {"precision": round(p, 3), "recall": round(r, 3), "f1": round(f, 3),
                       "false_positive_rate": round(fp / (fp + tn), 4) if fp + tn else 0},
        "lexical_baseline": {"precision": round(bp, 3), "recall": round(br, 3), "f1": round(bf1, 3),
                             "false_positive_rate": round(bfp / (bfp + tn), 4) if bfp + tn else 0},
        "per_type_recall (right type named)": {t: round(type_hit[t] / type_tot[t], 3) if type_tot[t] else None for t in TYPES},
        "per_type_support": dict(type_tot),
        "omissions": {"precision": round(op, 3), "recall": round(orc, 3), "f1": round(of, 3)},
        "seconds": round(time.time() - t0, 1),
    }
    print(json.dumps(res, indent=2))
    out = Path(__file__).parent / "results"
    out.mkdir(exist_ok=True)
    (out / f"seed{a.seed}{'_semantic' if a.semantic else ''}.json").write_text(json.dumps(res, indent=2))


if __name__ == "__main__":
    main()
