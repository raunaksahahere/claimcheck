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

### Installers (no Python needed): type `claimcheck` in a terminal
| OS | File | Installs to | How |
|---|---|---|---|
| Debian / Ubuntu | `claimcheck_<version>_amd64.deb` | `/usr/bin/claimcheck` | `sudo apt install ./claimcheck_<version>_amd64.deb` |
| Windows | `claimcheck-setup-<version>.exe` | `%LOCALAPPDATA%\Programs\claimcheck`, added to PATH | run it, then open a **new** PowerShell |
| macOS | `claimcheck-<version>-macos-<arm64/x86_64>.pkg` | `/usr/local/bin/claimcheck` | double-click, or `sudo installer -pkg <file> -target /` |

They are built by `.github/workflows/release.yml` (one job per OS, because PyInstaller cannot cross-compile). Only the
`.deb` has been built and run on a real machine so far; the Windows and macOS jobs are written but **have not been run**.
The installers are **unsigned**: Windows SmartScreen will warn ("More info", "Run anyway") and macOS Gatekeeper will
block the first launch (right-click the `.pkg`, Open; or `xattr -d com.apple.quarantine <file>`). Signing needs a
code-signing certificate (Windows) or an Apple Developer ID (macOS). The installers bundle the optional semantic layer
but not the model: it downloads about 270 MB on first use of the semantic check.

### From source
```bash
python3 -m venv .venv && .venv/bin/pip install -e ".[dev]"      # add ,semantic for the NLI layer
.venv/bin/claimcheck                                            # numbered menu
.venv/bin/pytest
```

### Using it
Run `claimcheck` with no arguments in a terminal and pick a number:
```
  1) Check a summary against a source note      (from a file path, or paste text and finish with END)
  2) Try the built-in example
  3) Toggle semantic check (currently off)
  4) Save the last report to a file
  5) Help: how to read results, limitations
  6) Start the optional web interface
  0) Quit
```
Scripting and automation use subcommands. The exit code is 1 when risk is high or medium.
```bash
claimcheck check --source note.txt --summary summary.txt [--semantic] [--json]
claimcheck --version
```
Python: `from claimcheck import check; report = check(source, summary, semantic=False)`.

### Semantic layer (optional)
`pip install -e ".[semantic]"` adds an NLI model (cross-encoder/nli-deberta-v3-xsmall, ONNX Runtime, CPU) that catches
meaning-level errors the rules miss. It is off by default. If the extra or the model is missing, `--semantic` falls
back to rules only and the report's `semantic.notice` says so. Settings: `CLAIMCHECK_NLI_MODEL`,
`CLAIMCHECK_NLI_CONTRA` (0.99), `CLAIMCHECK_NLI_NEUTRAL` (0.999).

### Web / API server and Docker (optional)
```bash
pip install -e ".[web]" && claimcheck serve            # http://127.0.0.1:8000, POST /api/check, GET /api/health
docker build -t claimcheck . && docker run -p 8000:8000 claimcheck
docker build --build-arg EXTRAS=web,semantic -t claimcheck-nli .     # with the NLI layer
```
The container runs as a non-root user and has a health check. The API has **no authentication, rate limiting or TLS**;
put it behind a reverse proxy and do not expose it to the internet as is.

## What it detects
| Type | Example |
|---|---|
| MEDICATION | drug not in source; stopped drug reported as continued; "no X" vs X given |
| DOSE | wrong dose or frequency (`lisinopril 20 mg` vs `10 mg`, `daily` vs `BID`) |
| NUMERIC | wrong lab / vital / age (`creatinine 2.4` vs `1.8`) |
| TEMPORAL | wrong duration or date (`6 weeks` vs `2 weeks`, `03/06` vs `03/05`) |
| NEGATION | "reports chest pain" vs "denies chest pain"; "no known allergies" vs a listed allergy |
| UNSUPPORTED_FACT | clinical content with no support in the source |
| SEMANTIC | (optional layer) an NLI model finds the source evidence contradicts the claim, with no lexical or numeric cue |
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

## Limitations
- Never run on real clinical notes. Real notes are messier (copy-forward text, tables, shorthand, misspellings).
- Rule-based: medication lexicon of about 200 names plus drug-suffix patterns. Unknown drugs are missed.
- Cannot catch meaning-level contradictions that have no lexical or numeric signal (see misses).
- Spelled-out numbers ("two weeks") are not compared. Reasonable inferences ("pneumonia" from consolidation) pass.
- Omission detection is limited to medications, allergies and follow-up, and relies on section headers
  like `Discharge Medications:` when present.
- The semantic layer is a general-domain NLI model (not clinical), is slower (about 45 ms per claim on one CPU here,
  versus rules-only at under 1 ms), and only runs on claims the rules left clean. It can contradict-flag a correct
  claim or miss a wrong one. Its first version over-flagged drug claims on the synthetic set (5.5% false alarms) because
  unrelated drug lines were used as evidence; a relevance filter fixed that, which is a reminder these results come from
  tuning on small and synthetic data.
- Not evaluated on real clinical text. `eval/mimic.py` is a ready harness for MIMIC-IV-Note (credentialed access
  required, run locally, nothing leaves the machine) but it has **never been run on real data**; its automatic
  controls only ran on my hand-written notes.
- The thresholds were calibrated on 8 errors in total. The rules' lexical check over-flags paraphrases (see above).
- Plans: run `eval/mimic.py` on MIMIC-IV-Note, fix the lexical false alarms (for example let strong NLI entailment
  clear a lexical-only flag), optional LLM judge.

## Layout
```
src/claimcheck/  tui.py cli.py (menu and commands)
                 text.py entities.py retrieval.py verify.py omissions.py pipeline.py  (engine)
                 semantic.py                                                          (optional NLI layer)
                 api.py cli.py static/index.html                                      (interfaces)
                 data.py                                                              (synthetic cases)
packaging/       build.py build_deb.sh claimcheck.iss build_pkg_macos.sh (installers); Dockerfile, .github/workflows
eval/            calibrate.py semantic_cases.py mimic.py
                 run_eval.py (synthetic)  run_hard.py + hard_cases.py (hand-written); both take --semantic
tests/           unit, API and regression tests
```
