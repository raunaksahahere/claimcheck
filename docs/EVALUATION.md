# Evaluation

Every number comes from a script in `eval/`. None of it is measured on real clinical notes. Read the caveat beside each
figure: the sets are small, and some thresholds were tuned on them.

Reproduce:

```bash
python eval/run_hard.py [--semantic]              # 9 hand-written cases
python eval/run_eval.py --n 1000 --seed 1 [--semantic]   # synthetic benchmark (semantic run takes about 5 minutes)
python eval/calibrate.py                          # threshold sweep, writes eval/results/calibration_rows.json
python eval/mimic.py --help                       # MIMIC-IV-Note harness (needs credentialed data; never run on real data)
```

**Hand-written hard set** (`eval/run_hard.py`: 9 realistic cases, 70 claims, 19 planted errors, paraphrase, aliases like
Coumadin/ASA, abbreviations like EF/WBC, dates, units). I wrote the expectations from clinical truth before running.

| | detected errors | false alarms on 51 clean claims | omissions found |
|---|---|---|---|
| First run | 18 / 19 | **5** | 4 / 5 |
| After fixing what it exposed* | 17 / 19 | 0 | 5 / 5 |

\*The fixes were general (abbreviation expansion, alias-aware lexical check, sentence splitting for "H. pylori",
status-window leakage, non-drug allergens). I tuned on this set, so the second row is a **development** number, not a
held-out one. The first-run detection of the "discontinued permanently" claim was luck from a false lexical signal;
after the fix it is a miss.

**v0.2 semantic layer, same set (development numbers):**

| | detected errors | false alarms on 51 clean claims | omissions found |
|---|---|---|---|
| Rules only | 17 / 19 | 0 | 5 / 5 |
| Rules + semantic | 19 / 19 | 0 | 5 / 5 |

The two additions are the two known misses below, both flagged as `SEMANTIC` contradictions. The thresholds
(contradiction 0.99, neutral 0.999) and the premise filter were chosen while looking at this set and at the synthetic
set, so treat 19/19 as a development number, not an accuracy claim. The data behind the thresholds is thin: the two
true positives scored 0.999 and the highest clean claim scored 0.975. With only 2 positives, that margin could move on
other notes. Neutral scores were 0.99+ even on clean claims, because retrieval gives the model partial evidence, so
the neutral to `unsupported` mapping is close to switched off. No SEMANTIC `unsupported` issue was exercised in the evaluation.

**Held-out meaning-level set** (`eval/semantic_cases.py`: 8 notes, 50 claims, 20 errors that are paraphrase/meaning
errors such as "surgical fixation" vs splint, "declined" vs "chose"). I wrote it from clinical truth before running the
semantic layer, and the thresholds were fixed before it existed, so this is closer to held-out than the sets above.
It is still tiny.

| | detected errors | false alarms on 30 clean claims |
|---|---|---|
| Rules only | 14 / 20 | **10 / 30** |
| Rules + semantic | 19 / 20 | 10 / 30 |

Two findings. (1) The semantic layer caught 5 of the 6 errors the rules missed, and added no false alarm (the one miss
is "Chest x-ray showed pneumonia", scored 0.9735, under the 0.99 threshold). (2) **The rules engine itself raises 10
false alarms on these clean paraphrases**, almost all from the lexical "not found in the source" check ("kidney
infection" vs pyelonephritis, "oral cephalosporin" vs cefpodoxime). The semantic layer can only add issues, so it does
not reduce them. This is the biggest weakness the new set exposed: the hard set (9 cases) did not show it.

**Threshold calibration** (`eval/calibrate.py`, output in `docs/calibration.txt`). Contradiction at 0.99 gave 0 new
false alarms on 422 tuning claims and on the 20 held-out clean claims; lowering to 0.975 gained no more on the tuning
data and added 4 false alarms. Neutral-to-unsupported never caught an error at any threshold and added up to 59 false
alarms at 0.9, so it stays at 0.999 (practically off). Only 8 errors are in the calibration data, so the bounds are wide.

**Known misses of the rules engine (the semantic layer catches both on this set):**
- "Metformin was *discontinued permanently*" when the source says "held, will be resumed in 2 weeks".
- "Psychiatry recommended *inpatient* admission" when the source says outpatient therapy. No negation cue, only meaning.
Both need a semantic layer, which is the optional v0.2 NLI layer.

**Synthetic benchmark** (`eval/run_eval.py`, templated notes with injected errors): about 100% precision and recall
on 1,000 held-out cases (seed 1), versus F1 0.22 for a lexical-overlap baseline. With the semantic layer on: recall
1.000 (one more claim), false positive rate 0.0%, so it does not regress here. **Do not read this as accuracy.** The
generator and the extractor share the same assumptions, so it only proves the pipeline is wired correctly and that
plain text overlap cannot find these errors. The hard set above is the more honest number, and even it is 9 cases.

