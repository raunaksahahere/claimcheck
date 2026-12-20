"""Calibrate the semantic layer's thresholds on labelled claims, with a split that keeps tuning and checking apart.

    python eval/calibrate.py                  # hard set + semantic_cases + synthetic seed 21
    python eval/calibrate.py --n-synth 100

What it measures. For every claim the rules left unflagged and the NLI layer is allowed to judge, the NLI result is
cached once, then thresholds are swept offline. A "gain" is an error the rules missed that the layer now flags; a
"new false alarm" is a clean claim the rules passed that the layer now flags. Claims the rules already flagged
cannot change status, so they are not counted.

Split: thresholds are CHOSEN on the tuning split (hard set + synthetic) and CHECKED on the held-out split
(semantic_cases.py, written separately). With so few positives, read the held-out column as an estimate of
false-alarm risk with a very wide error bar, not as accuracy.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from claimcheck import check
from claimcheck.data import generate_dataset
from claimcheck.pipeline import nli_premises
from claimcheck.semantic import get_verifier
from claimcheck.verify import SourceIndex

import hard_cases
import semantic_cases


def collect(nli, source: str, summary: str, labels: dict[str, bool] | None, gt: list[bool] | None, split: str):
    """Yield dicts for every NLI-eligible, rules-unflagged claim."""
    rep = check(source, summary)
    idx = SourceIndex.build(source)
    for n, c in enumerate(rep["claims"]):
        prem = nli_premises(c, idx)
        if prem is None or c["verdict"] != "supported":
            continue
        if labels is not None:
            hit = [e for sub, e in labels.items() if sub.lower() in c["text"].lower()]
            if len(hit) != 1:
                continue
            is_err = hit[0]
        else:
            if gt is None or n >= len(gt):
                continue
            is_err = gt[n]
        r = nli.judge(c["text"], prem)
        yield {"split": split, "text": c["text"], "error": bool(is_err), "label": r.label,
               "p_contra": r.probs["contradiction"], "p_neutral": r.probs["neutral"], "p_ent": r.probs["entailment"],
               "score": r.score}


def gather(nli, n_synth: int, seed: int) -> list[dict]:
    rows = []
    for c in hard_cases.CASES:
        lab = {s: w != "clean" for s, w in c["expect"]}
        rows += collect(nli, c["source"], c["summary"], lab, None, "tune")
    for c in semantic_cases.CASES:
        lab = {s: w == "error" for s, w in c["expect"]}
        rows += collect(nli, c["source"], c["summary"], lab, None, "heldout")
    for c in generate_dataset(n_synth, seed):
        gt = [g["label"] != "clean" for g in c["sentences"]]
        if len(gt) != len(c["sentences"]):
            continue
        from claimcheck.text import split_sentences
        if len(split_sentences(c["summary"])) != len(gt):
            continue
        rows += collect(nli, c["source"], c["summary"], None, gt, "tune")
    return rows


def fire(r: dict, contra: float, neutral: float) -> bool:
    return (r["label"] == "contradiction" and r["score"] >= contra) or (r["label"] == "neutral" and r["score"] >= neutral)


def table(rows, contra_grid, neutral):
    out = []
    for t in contra_grid:
        g = {}
        for sp in ("tune", "heldout"):
            sub = [r for r in rows if r["split"] == sp]
            g[sp] = (sum(fire(r, t, neutral) for r in sub if r["error"]),
                     sum(r["error"] for r in sub),
                     sum(fire(r, t, neutral) for r in sub if not r["error"]),
                     sum(not r["error"] for r in sub))
        out.append((t, g))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n-synth", type=int, default=60)
    ap.add_argument("--seed", type=int, default=21)
    a = ap.parse_args()
    nli, why = get_verifier()
    if nli is None:
        raise SystemExit("semantic layer unavailable: " + str(why))
    rows = gather(nli, a.n_synth, a.seed)
    Path(__file__).parent.joinpath("results").mkdir(exist_ok=True)
    Path(__file__).parent.joinpath("results", "calibration_rows.json").write_text(json.dumps(rows, indent=1))
    n = {sp: (sum(r["error"] for r in rows if r["split"] == sp), sum(not r["error"] for r in rows if r["split"] == sp))
         for sp in ("tune", "heldout")}
    print(f"NLI-judged claims the rules left unflagged: tune {n['tune'][0]} errors / {n['tune'][1]} clean; "
          f"heldout {n['heldout'][0]} errors / {n['heldout'][1]} clean\n")
    grid = [0.5, 0.8, 0.9, 0.95, 0.975, 0.99, 0.995, 0.999, 0.9999]
    print("CONTRADICTION threshold sweep (neutral off).  gain = errors flagged, new FA = clean claims flagged")
    print(f"{'thr':>7} | {'tune gain':>11} {'tune newFA':>11} | {'heldout gain':>13} {'heldout newFA':>14}")
    for t, g in table(rows, grid, 2.0):
        a_, b_, c_, d_ = g["tune"]; e_, f_, g_, h_ = g["heldout"]
        print(f"{t:>7} | {a_:>5}/{b_:<5} {c_:>5}/{d_:<5} | {e_:>6}/{f_:<6} {g_:>7}/{h_:<6}")
    print("\nNEUTRAL -> unsupported sweep (contradiction fixed at 0.99)")
    for t in (0.9, 0.99, 0.999, 0.9999, 2.0):
        sub = {sp: [r for r in rows if r["split"] == sp] for sp in ("tune", "heldout")}
        s = {sp: (sum(r["label"] == "neutral" and r["score"] >= t for r in sub[sp] if r["error"]),
                  sum(r["label"] == "neutral" and r["score"] >= t for r in sub[sp] if not r["error"])) for sp in sub}
        print(f"  neutral>={t:<6}: tune gain {s['tune'][0]}, newFA {s['tune'][1]} | heldout gain {s['heldout'][0]}, "
              f"newFA {s['heldout'][1]}")
    print("\nHighest-scoring CLEAN claims judged contradictory (these set the false-alarm floor):")
    for r in sorted((r for r in rows if not r["error"] and r["label"] == "contradiction"), key=lambda r: -r["score"])[:6]:
        print(f"  {r['score']:.4f} [{r['split']}] {r['text'][:90]}")
    print("Lowest-scoring ERROR claims judged contradictory:")
    for r in sorted((r for r in rows if r["error"] and r["label"] == "contradiction"), key=lambda r: r["score"])[:6]:
        print(f"  {r['score']:.4f} [{r['split']}] {r['text'][:90]}")
    print("Errors the NLI judged entailment/neutral (missed):")
    for r in [r for r in rows if r["error"] and r["label"] != "contradiction"][:12]:
        print(f"  {r['label']} {r['score']:.3f} [{r['split']}] {r['text'][:90]}")


if __name__ == "__main__":
    main()
