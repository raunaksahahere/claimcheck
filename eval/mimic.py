"""Evaluation harness for MIMIC-IV-Note discharge notes. It runs on YOUR machine with YOUR credentialed copy.

MIMIC-IV requires PhysioNet credentialing and a signed data use agreement (https://physionet.org/content/mimic-iv-note/).
Under that agreement do not send the notes to an external API (including hosted LLMs) unless the provider is
approved for it. Nothing here makes a network call. Outputs are written under --work (git-ignored, keep it local).

Three stages:

  1. prepare   sample discharge notes -> work/sources.jsonl
       python eval/mimic.py prepare --notes /path/to/discharge.csv.gz --n 200 --seed 1 --work work/mimic

  2. controls  automatic test on REAL note text, no summarizer needed. Clean control = sentences copied verbatim from
               the note (should never be flagged). Perturbed = the same sentence with one number changed (should
               be flagged). Measures false alarms and number-error recall on real, messy text.
       python eval/mimic.py controls --work work/mimic [--semantic]

  3. review    for real LLM summaries (work/pairs.jsonl: {"id","source","summary"} per line, written by you from
               your own approved summarizer): sample claims into a CSV, fill the `human_label` column
               (ok / unsupported / contradicted) by reading the note, then score.
       python eval/mimic.py review --work work/mimic --sample 150
       python eval/mimic.py score  --review work/mimic/review.csv

Stage 2 is automatic but narrow (numbers only; a perturbed number can land on another value that is genuinely in the
note, which then correctly passes, so recall there is slightly understated). Stage 3 is the real measurement of precision; recall on real
summaries additionally needs known errors, which is why the review CSV also samples unflagged claims.
"""
from __future__ import annotations

import argparse
import csv
import gzip
import json
import math
import random
import re
import sys
from pathlib import Path

from claimcheck import check
from claimcheck.text import split_sentences

NUM = re.compile(r"(?<![\w.])(\d+(?:\.\d+)?)(?![\w.]*\d)")


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    if n == 0:
        return (0.0, 1.0)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))


def fmt(k: int, n: int) -> str:
    lo, hi = wilson(k, n)
    return f"{k}/{n} = {k / n:.3f}  (95% CI {lo:.3f}-{hi:.3f})" if n else "0/0"


def _open(p: Path):
    return gzip.open(p, "rt", encoding="utf-8", newline="") if str(p).endswith(".gz") else open(p, encoding="utf-8", newline="")


def prepare(a):
    csv.field_size_limit(sys.maxsize)
    rows = []
    with _open(Path(a.notes)) as f:
        for r in csv.DictReader(f):
            if len(r.get("text", "")) >= a.min_chars:
                rows.append({"id": r.get("note_id") or r.get("hadm_id"), "source": r["text"]})
    if not rows:
        raise SystemExit("no notes found: expected MIMIC-IV-Note discharge.csv(.gz) with a 'text' column")
    random.Random(a.seed).shuffle(rows)
    work = Path(a.work)
    work.mkdir(parents=True, exist_ok=True)
    with open(work / "sources.jsonl", "w", encoding="utf-8") as f:
        for r in rows[: a.n]:
            f.write(json.dumps(r) + "\n")
    print(f"wrote {min(a.n, len(rows))} of {len(rows)} eligible notes to {work / 'sources.jsonl'}")


def perturb_number(sentence: str, rng: random.Random) -> str | None:
    """Change one number in the sentence to a clearly different one. None if there is no usable number."""
    ms = [m for m in NUM.finditer(sentence) if float(m.group(1)) != 0 and len(m.group(1)) <= 6]
    if not ms:
        return None
    m = rng.choice(ms)
    v = float(m.group(1))
    nv = v * rng.choice([2, 0.5, 3, 1.5]) if "." not in m.group(1) else v * rng.choice([2, 0.5, 1.5])
    new = f"{nv:.1f}".rstrip("0").rstrip(".") if "." in m.group(1) else str(int(round(nv)))
    if new == m.group(1):
        new = str(int(v) + 7)
    return sentence[: m.start()] + new + sentence[m.end():]


def controls(a):
    rng = random.Random(a.seed)
    src = [json.loads(l) for l in open(Path(a.work) / "sources.jsonl", encoding="utf-8")]
    clean_n = clean_fp = pert_n = pert_hit = 0
    fp_examples, miss_examples = [], []
    for r in src:
        sents = [s.text for s in split_sentences(r["source"]) if 30 <= len(s.text) <= 300 and "\n" not in s.text]
        rng.shuffle(sents)
        for s in sents[: a.per_note]:
            p = perturb_number(s, rng)
            rep = check(r["source"], s, semantic=a.semantic)
            if len(rep["claims"]) == 1:
                clean_n += 1
                if rep["claims"][0]["verdict"] in ("unsupported", "contradicted"):
                    clean_fp += 1
                    fp_examples.append((s, [i["detail"] for i in rep["claims"][0]["issues"]]))
            if p:
                rep = check(r["source"], p, semantic=a.semantic)
                if len(rep["claims"]) == 1:
                    pert_n += 1
                    if rep["claims"][0]["verdict"] in ("unsupported", "contradicted"):
                        pert_hit += 1
                    else:
                        miss_examples.append((s, p))
    print(f"semantic layer: {'on' if a.semantic else 'off'}; notes: {len(src)}")
    print(f"verbatim clean sentences flagged (false alarms): {fmt(clean_fp, clean_n)}")
    print(f"number-perturbed sentences flagged (recall):     {fmt(pert_hit, pert_n)}")
    for s, d in fp_examples[:8]:
        print("  FALSE+", s[:120], d[:1])
    for s, p in miss_examples[:8]:
        print("  MISSED", p[:120])
    print("\nThese are control numbers on copied text: they bound engine behaviour on real formatting, they are NOT "
          "the accuracy on LLM summaries. Use `review` for that.")


def review(a):
    rng = random.Random(a.seed)
    pairs = [json.loads(l) for l in open(Path(a.work) / "pairs.jsonl", encoding="utf-8")]
    flagged, unflagged = [], []
    for p in pairs:
        rep = check(p["source"], p["summary"], semantic=a.semantic)
        for c in rep["claims"]:
            row = {"pair_id": p["id"], "claim": c["text"], "engine_verdict": c["verdict"],
                   "issues": " | ".join(f"{i['type']}: {i['detail']}" for i in c["issues"]),
                   "evidence": " || ".join(e["text"] for e in c["evidence"][:2]), "human_label": ""}
            (flagged if c["verdict"] in ("unsupported", "contradicted") else unflagged).append(row)
    rng.shuffle(flagged); rng.shuffle(unflagged)
    half = a.sample // 2
    out = flagged[:half] + unflagged[: a.sample - min(half, len(flagged))]
    with open(Path(a.work) / "review.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0].keys()))
        w.writeheader(); w.writerows(out)
    print(f"wrote {len(out)} claims ({min(half, len(flagged))} flagged, rest unflagged) to review.csv; "
          f"fill human_label with ok / unsupported / contradicted, then run `score`.")


def score(a):
    rows = [r for r in csv.DictReader(open(a.review, encoding="utf-8", newline="")) if r["human_label"].strip()]
    if not rows:
        raise SystemExit("no rows have a human_label yet")
    bad = lambda r: r["human_label"].strip().lower() in ("unsupported", "contradicted")
    fl = lambda r: r["engine_verdict"] in ("unsupported", "contradicted")
    tp = sum(fl(r) and bad(r) for r in rows); fp = sum(fl(r) and not bad(r) for r in rows)
    fn = sum((not fl(r)) and bad(r) for r in rows)
    print(f"labelled claims: {len(rows)}")
    print(f"precision of flags: {fmt(tp, tp + fp)}")
    print(f"errors in the unflagged sample that the engine missed: {fmt(fn, sum(not fl(r) for r in rows))}")
    print("Note: the sample over-represents flagged claims, so do not read recall from this CSV; estimate it from the "
          "unflagged miss rate above and the true proportion of unflagged claims.")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("prepare"); p.add_argument("--notes", required=True); p.add_argument("--n", type=int, default=200)
    p.add_argument("--min-chars", type=int, default=1500); p.add_argument("--seed", type=int, default=1)
    p.add_argument("--work", default="work/mimic"); p.set_defaults(f=prepare)
    c = sub.add_parser("controls"); c.add_argument("--work", default="work/mimic")
    c.add_argument("--per-note", type=int, default=10); c.add_argument("--seed", type=int, default=1)
    c.add_argument("--semantic", action="store_true"); c.set_defaults(f=controls)
    r = sub.add_parser("review"); r.add_argument("--work", default="work/mimic"); r.add_argument("--sample", type=int, default=150)
    r.add_argument("--seed", type=int, default=1); r.add_argument("--semantic", action="store_true"); r.set_defaults(f=review)
    s = sub.add_parser("score"); s.add_argument("--review", required=True); s.set_defaults(f=score)
    a = ap.parse_args(argv)
    a.f(a)


if __name__ == "__main__":
    main()
