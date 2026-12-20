# claimcheck

Check an LLM-written clinical summary against its source note. Every summary claim gets a verdict
(`supported` / `unsupported` / `contradicted`) with the evidence behind it, and safety-critical items the summary
leaves out (discharge medications, allergies, follow-up) are listed as omissions.

> **Research prototype. Not a medical device, not clinically validated.** It flags text that disagrees with or is not
> supported by the source. A human must review every output. Do not paste identifiable patient data.

## Why
LLM summaries of clinical notes extract well but invent or distort details, and medication, dose, number, date and
negation errors do the most harm. Automatic text-overlap metrics do not catch them. claimcheck is a verification layer
that sits between any summarizer and the clinician, runs on a laptop CPU, and sends nothing off the machine.

## Quick start
```bash
python3 -m venv .venv && .venv/bin/pip install -e ".[dev]"
.venv/bin/claimcheck serve            # web UI at http://127.0.0.1:8000, click "Load example"
.venv/bin/claimcheck check --source note.txt --summary summary.txt
.venv/bin/pytest                      # 20 tests
```
Python: `from claimcheck import check; report = check(source, summary)`.
HTTP: `POST /api/check {"source": "...", "summary": "..."}`.

## What it detects
| Type | Example |
|---|---|
| MEDICATION | drug not in source; stopped drug reported as continued; "no X" vs X given |
| DOSE | wrong dose or frequency (`lisinopril 20 mg` vs `10 mg`, `daily` vs `BID`) |
| NUMERIC | wrong lab / vital / age (`creatinine 2.4` vs `1.8`) |
| TEMPORAL | wrong duration or date (`6 weeks` vs `2 weeks`, `03/06` vs `03/05`) |
| NEGATION | "reports chest pain" vs "denies chest pain"; "no known allergies" vs a listed allergy |
| UNSUPPORTED_FACT | clinical content with no support in the source |
| OMISSION | discharge medication, allergy or follow-up missing from the summary |

Design and roadmap: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

## Results (read the caveats)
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

**Known misses (kept in the set on purpose):**
- "Metformin was *discontinued permanently*" when the source says "held, will be resumed in 2 weeks".
- "Psychiatry recommended *inpatient* admission" when the source says outpatient therapy. No negation cue, only meaning.
Both need a semantic (NLI/LLM) layer. That is the v0.2 plan.

**Synthetic benchmark** (`eval/run_eval.py`, templated notes with injected errors): about 100% precision and recall
on 1,000 held-out cases (seed 1), versus F1 0.22 for a lexical-overlap baseline. **Do not read this as accuracy.** The
generator and the extractor share the same assumptions, so it only proves the pipeline is wired correctly and that
plain text overlap cannot find these errors. The hard set above is the more honest number, and even it is 9 cases.

## Limitations
- Never run on real clinical notes. Real notes are messier (copy-forward text, tables, shorthand, misspellings).
- Rule-based: medication lexicon of about 200 names plus drug-suffix patterns. Unknown drugs are missed.
- Cannot catch meaning-level contradictions that have no lexical or numeric signal (see misses).
- Spelled-out numbers ("two weeks") are not compared. Reasonable inferences ("pneumonia" from consolidation) pass.
- Omission detection is limited to medications, allergies and follow-up, and relies on section headers
  like `Discharge Medications:` when present.
- Plans: MIMIC-IV evaluation (credentialed access required), NLI model on CPU, optional LLM judge.

## Layout
```
src/claimcheck/  text.py entities.py retrieval.py verify.py omissions.py pipeline.py  (engine)
                 api.py cli.py static/index.html                                      (interfaces)
                 data.py                                                              (synthetic cases)
eval/            run_eval.py (synthetic)  run_hard.py + hard_cases.py (hand-written)
tests/           unit, API and regression tests
```
