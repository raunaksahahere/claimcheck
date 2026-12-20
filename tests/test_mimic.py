import csv
import gzip
import json
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "eval"))
import mimic  # noqa: E402
from claimcheck.data import generate_dataset  # noqa: E402


def test_wilson_and_perturb():
    lo, hi = mimic.wilson(8, 10)
    assert 0.4 < lo < 0.8 < hi < 1.0 and mimic.wilson(0, 0) == (0.0, 1.0)
    out = mimic.perturb_number("Lisinopril 20 mg daily was started.", random.Random(1))
    assert out and out != "Lisinopril 20 mg daily was started." and "mg" in out
    assert mimic.perturb_number("No numbers here at all.", random.Random(1)) is None


def test_pipeline_on_fake_mimic_format(tmp_path, capsys):
    """Plumbing test only: a fake discharge.csv.gz built from the synthetic generator, not real data."""
    cases = generate_dataset(6, 5)
    f = tmp_path / "discharge.csv.gz"
    with gzip.open(f, "wt", newline="") as g:
        w = csv.DictWriter(g, fieldnames=["note_id", "subject_id", "text"]); w.writeheader()
        for i, c in enumerate(cases):
            w.writerow({"note_id": f"n{i}", "subject_id": i, "text": c["source"] * 6})
    work = tmp_path / "w"
    mimic.main(["prepare", "--notes", str(f), "--n", "4", "--min-chars", "100", "--work", str(work)])
    assert len(open(work / "sources.jsonl").readlines()) == 4
    mimic.main(["controls", "--work", str(work), "--per-note", "4"])
    out = capsys.readouterr().out
    assert "false alarms" in out and "recall" in out
    with open(work / "pairs.jsonl", "w") as g:
        for i, c in enumerate(cases[:3]):
            g.write(json.dumps({"id": f"n{i}", "source": c["source"], "summary": c["summary"]}) + "\n")
    mimic.main(["review", "--work", str(work), "--sample", "10"])
    rows = list(csv.DictReader(open(work / "review.csv")))
    for r in rows:
        r["human_label"] = "contradicted" if r["engine_verdict"] == "contradicted" else "ok"
    with open(work / "review.csv", "w", newline="") as g:
        w = csv.DictWriter(g, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
    mimic.main(["score", "--review", str(work / "review.csv")])
    assert "precision of flags" in capsys.readouterr().out
