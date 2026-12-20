<p align="center">
  <img src="docs/assets/banner.svg" alt="claimcheck: check a clinical summary against its source note. A verdict and evidence for every claim, running locally on a CPU." width="100%">
</p>

<p align="center">
  <a href="https://github.com/raunaksahahere/claimcheck/actions/workflows/ci.yml"><img src="https://github.com/raunaksahahere/claimcheck/actions/workflows/ci.yml/badge.svg" alt="CI status"></a>
  <a href="https://github.com/raunaksahahere/claimcheck/releases/tag/v0.2.0"><img src="https://img.shields.io/badge/release-v0.2.0-7c3aed" alt="Release v0.2.0"></a>
  <img src="https://img.shields.io/badge/Python-%E2%89%A5%203.10-3776AB?logo=python&logoColor=white" alt="Python 3.10 or later">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-Apache--2.0-blue" alt="License: Apache-2.0"></a>
  <img src="https://img.shields.io/badge/status-research%20prototype-orange" alt="Status: research prototype">
  <img src="https://img.shields.io/badge/NLI-ONNX%20Runtime%20%C2%B7%20CPU-005CED?logo=onnx&logoColor=white" alt="Optional NLI layer on ONNX Runtime, CPU only">
</p>

<p align="center">
  <a href="#quick-start"><b>Quickstart</b></a> ·
  <a href="#what-it-catches"><b>What it catches</b></a> ·
  <a href="#how-it-works"><b>How it works</b></a> ·
  <a href="#evidence"><b>Evidence</b></a> ·
  <a href="#privacy"><b>Privacy</b></a> ·
  <a href="#limitations"><b>Limitations</b></a> ·
  <a href="#documentation"><b>Documentation</b></a>
</p>

---

**Check an LLM-written clinical summary against its source note, claim by claim, on your own machine.**

> [!IMPORTANT]
> **Research prototype. Not a medical device, not clinically validated, never run on real patient notes.** It flags text
> that disagrees with, or is not supported by, the source. A clean report does not mean a summary is safe. A human must
> review every output. Do not paste identifiable patient data.

LLM summaries of clinical notes read well and still invent or distort details. Medication, dose, number, date and
negation errors do the most harm, and text-overlap metrics do not catch them. claimcheck is a verification layer that
sits between any summarizer and the clinician. It gives every summary claim a verdict (`supported`, `unsupported` or
`contradicted`) with the source evidence behind it, and lists safety-critical items the summary leaves out: discharge
medications, allergies and follow-up. It runs on a laptop CPU and sends nothing off the machine.

```mermaid
flowchart LR
  N[Source note] --> S1[Split into<br/>evidence sentences]
  M[LLM summary] --> S2[Split into claims]
  S2 --> E[Extract meds, doses,<br/>numbers, dates, negation]
  S1 --> R[Retrieve evidence<br/>BM25 + drug mentions]
  E --> V
  R --> V["Typed rules<br/>medication · dose · numeric<br/>temporal · negation · unsupported"]
  V -->|rules found nothing| NLI["Optional NLI model<br/>CPU, ONNX"]
  V --> OUT
  NLI --> OUT["Verdict + evidence<br/>per claim"]
  N --> O[Find omissions<br/>meds · allergies · follow-up]
  O --> OUT
```

Real output of the built-in example (menu option 2). Three planted errors and one omission:

```console
$ claimcheck check --source note.txt --summary summary.txt
OK 77-year-old woman admitted with an acute right MCA stroke.
OK CT of the head showed no hemorrhage.
OK She was found to have atrial fibrillation and started on apixaban 5 mg twice daily.
XX Atorvastatin was increased to 40 mg daily.
      [critical] DOSE (contradicted): atorvastatin: summary dose 40 mg, source 20 mg / 80 mg.
XX Aspirin was continued.
      [critical] MEDICATION (contradicted): Summary implies aspirin is active; the source says it was stopped.
OK NIH stroke scale improved from 6 to 2.
OK BP on arrival was 168/94.
XX She was hospitalized for 10 days.
      [major] TEMPORAL (contradicted): Summary says 10 days; source says 7 days.
OK Follow-up with neurology in 4 weeks.
!! OMITTED [critical] Allergy to codeine is in the source but not the summary.

9 claims: 6 supported, 0 unsupported, 3 contradicted; 1 omissions; risk=high
```

## Three verdicts, and what each means

| Verdict | Meaning |
|---|---|
| ✅ **supported** | Nothing in the retrieved source evidence conflicts with the claim, and its checkable details match. |
| ⚠️ **unsupported** | The source does not say this: a drug, number or fact that is not there. |
| ❌ **contradicted** | The source says something different: a wrong dose, number, duration, status or polarity. |

A claim with too little checkable content is shown as `unchecked`. The rules never guess: they prefer `unsupported`.

## What it catches

| Type | Example |
|---|---|
| MEDICATION | drug not in source; stopped drug reported as continued; "no X" vs X given |
| DOSE | wrong dose or frequency (`lisinopril 20 mg` vs `10 mg`, `daily` vs `BID`) |
| NUMERIC | wrong lab, vital or age (`creatinine 2.4` vs `1.8`) |
| TEMPORAL | wrong duration or date (`6 weeks` vs `2 weeks`, `03/06` vs `03/05`) |
| NEGATION | "reports chest pain" vs "denies chest pain"; "no known allergies" vs a listed allergy |
| UNSUPPORTED_FACT | clinical content with no support in the source |
| SEMANTIC | *(optional NLI layer)* the source contradicts the claim with no lexical or numeric cue, such as "discontinued permanently" vs "held, will be resumed" |
| OMISSION | discharge medication, allergy or follow-up missing from the summary |

## Why

A summary can be fluent, well organised and wrong in one number. Overlap metrics reward similarity to a reference, not
agreement with the source. The errors that matter are exact: a dose, a unit, a duration, a negation, a drug that was
stopped. Exact checks on those are cheap, deterministic and explainable, so claimcheck does them with rules first. A
learned NLI model then looks at the claims the rules passed, to catch the paraphrase-level errors rules cannot see.
It can only add issues and never overrides a rules `contradicted`.

## How it works

1. **Segment** (`text.py`): split the summary into claims (with character offsets) and the source into evidence sentences.
2. **Extract** (`entities.py`): medications (a lexicon of about 200 names plus drug-suffix patterns) with dose, frequency
   and status; measurements; durations; dates; ages; negation scope.
3. **Retrieve** (`retrieval.py`): BM25 over source sentences, plus any sentence that mentions a medication in the claim.
4. **Verify** (`verify.py`): typed checks per claim. Each issue is `contradicted` or `unsupported`, with a severity.
5. **Semantic** (`semantic.py`, optional): an NLI cross-encoder judges claims the rules left clean. A contradiction at
   p ≥ 0.99 becomes a `SEMANTIC` issue; the neutral-to-`unsupported` threshold (0.999) is practically off because it
   never helped in evaluation. A claim naming a drug is judged only against sentences about that drug.
6. **Omissions** (`omissions.py`): discharge medications, allergies and follow-up in the source that the summary never mentions.
7. **Report** (`pipeline.py`): claims, verdicts, issues, evidence, counts and a risk level.

Design notes and roadmap: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

## Quick start

### Installers (no Python needed): type `claimcheck` in a terminal

| OS | File | Installs to | How |
|---|---|---|---|
| Debian / Ubuntu | `claimcheck_<version>_amd64.deb` | `/usr/bin/claimcheck` | `sudo apt install ./claimcheck_<version>_amd64.deb` |
| Windows | `claimcheck-setup-<version>.exe` | `%LOCALAPPDATA%\Programs\claimcheck`, added to PATH | run it, then open a **new** PowerShell |
| macOS | `claimcheck-<version>-macos-<arm64 or x86_64>.pkg` | `/usr/local/bin/claimcheck` | double-click, or `sudo installer -pkg <file> -target /` |

Download from the [releases page](https://github.com/raunaksahahere/claimcheck/releases). The installers are built by
`.github/workflows/release.yml`, one job per OS. They are **unsigned**: Windows SmartScreen will warn ("More info", "Run
anyway") and macOS Gatekeeper blocks the first launch (right-click the `.pkg`, Open; or
`xattr -d com.apple.quarantine <file>`). They bundle the optional semantic layer but not its model, which downloads
(about 270 MB) the first time you use the semantic check. The Linux `.deb` has been install-tested; the Windows and
macOS installers were built and had `--version` checked on real runners but have not been installed and used end to end.

### From source

```bash
git clone https://github.com/raunaksahahere/claimcheck && cd claimcheck
python3 -m venv .venv && .venv/bin/pip install -e ".[dev]"      # add ,semantic for the NLI layer
.venv/bin/claimcheck                                            # opens the numbered menu
.venv/bin/pytest -q
```

## Using claimcheck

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

| Command | Purpose |
|---|---|
| `claimcheck` | Numbered menu (in a terminal). In a script it prints help. |
| `claimcheck menu [--semantic]` | Open the menu explicitly. |
| `claimcheck check --source note.txt --summary summary.txt [--semantic] [--json]` | One-shot check; `-` reads stdin. |
| `claimcheck serve [--host H] [--port P]` | Optional web UI and API (needs the `web` extra). |
| `claimcheck --version` | Print the version. |

Exit codes for `check`: `0` low or no risk, `1` risk is high or medium. Python: `from claimcheck import check;
report = check(source, summary, semantic=False)`.

### Semantic layer (optional)

```bash
pip install -e ".[semantic]"          # ONNX Runtime, tokenizers, huggingface_hub; model downloads on first use
claimcheck check --source note.txt --summary summary.txt --semantic
```

It is off by default. If the extra or the model is missing, `--semantic` falls back to rules only and the report's
`semantic.notice` says why. Settings: `CLAIMCHECK_NLI_MODEL` (default `cross-encoder/nli-deberta-v3-xsmall`),
`CLAIMCHECK_NLI_CONTRA` (0.99), `CLAIMCHECK_NLI_NEUTRAL` (0.999). It costs about 45 ms per claim on one CPU, against
under 1 ms for rules only.

### Web, API and Docker (optional)

```bash
pip install -e ".[web]" && claimcheck serve        # http://127.0.0.1:8000, POST /api/check, GET /api/health
docker build -t claimcheck . && docker run -p 8000:8000 claimcheck
docker build --build-arg EXTRAS=web,semantic -t claimcheck-nli .
```

`POST /api/check {"source": "...", "summary": "...", "semantic": false}`. The container runs as a non-root user with a
health check. The API has **no authentication, rate limiting or TLS**: put it behind a reverse proxy and do not expose it
to the internet as is.

## Evidence

Every number comes from a script in `eval/`. None of it is measured on real clinical notes, the sets are small, and some
thresholds were tuned on them. [docs/EVALUATION.md](docs/EVALUATION.md) has every table and caveat.

| Question | Result | Source |
|---|---|---|
| Does the rules engine find planted errors on 9 hand-written, paraphrase-heavy cases? | 17 of 19 errors, 0 false alarms on 51 clean claims, 5 of 5 omissions. **A development number**: I tuned the rules on this set. | `eval/run_hard.py` |
| Does the semantic layer add to that? | 19 of 19, still 0 false alarms. It catches the two known misses ("discontinued permanently", "inpatient admission"). Also a development number. | `eval/run_hard.py --semantic` |
| What about a newer held-out set of meaning-level errors? | Rules only: 14 of 20 errors, **10 of 30 clean claims falsely flagged**. With semantic: 19 of 20, still 10 of 30. | `eval/semantic_cases.py` |
| Where do the false alarms come from? | The rules' lexical "not found in the source" check over-flags paraphrases ("kidney infection" vs pyelonephritis). The semantic layer only adds issues, so it does not reduce them. This is the biggest known weakness. | [docs/EVALUATION.md](docs/EVALUATION.md) |
| How were the NLI thresholds chosen? | A sweep on 422 clean and 8 error claims. Contradiction at 0.99 added 0 false alarms; 0.975 added 4 for no extra catches; neutral never caught anything. Bounds are wide. | `eval/calibrate.py`, [docs/calibration.txt](docs/calibration.txt) |
| Synthetic benchmark (1,000 templated cases)? | About 100% precision and recall, against F1 0.22 for a lexical-overlap baseline. **Not an accuracy**: the generator and the extractor share assumptions. | `eval/run_eval.py` |

Reproduce: `python eval/run_hard.py [--semantic]`, `python eval/run_eval.py --n 1000 --seed 1 [--semantic]`,
`python eval/calibrate.py`. `eval/mimic.py` is a harness for MIMIC-IV-Note that needs credentialed access and has **never
been run on real data**.

## Privacy

- The CLI, the library and the menu make no network calls. The only network access is the optional semantic check
  downloading its model from the Hugging Face Hub, once, the first time you turn it on. Note text is never sent anywhere.
- Nothing is written to disk unless you choose "Save the last report". The web server does not log request bodies.
- `eval/mimic.py` reads MIMIC-IV-Note only from a copy you obtained under the PhysioNet data use agreement, makes no
  network calls, and keeps outputs under a git-ignored `work/` folder. Do not send those notes to an external API.
- No patient data is in this repository. The example, the hard cases and the synthetic generator are invented.

## Limitations

> [!IMPORTANT]
> The rules are written for English discharge-style notes and use a lexicon of about 200 drugs plus suffix patterns, so
> unknown drugs are missed. The semantic layer is a general-domain NLI model, not a clinical one. Both can flag a correct
> claim or pass a wrong one, and the rules over-flag clean paraphrases. Nothing has been tested on real notes, which are
> messier (copy-forward text, tables, shorthand, misspellings).
>
> Read [docs/limitations.md](docs/limitations.md) before relying on a clean report.

## Documentation

| Document | Contents |
|---|---|
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | Pipeline, the semantic layer, interfaces, roadmap |
| [docs/EVALUATION.md](docs/EVALUATION.md) | Every result table, the caveats, how to reproduce |
| [docs/limitations.md](docs/limitations.md) | What claimcheck cannot catch |
| [docs/calibration.txt](docs/calibration.txt) | Raw output of the threshold sweep |
| [CHANGELOG.md](CHANGELOG.md) | What changed in each version |

## Development

<details>
<summary><b>Build, test and repository layout</b></summary>

```bash
.venv/bin/pytest -q                         # 45 tests; the 4 real-model tests skip without the semantic extra
.venv/bin/python eval/run_hard.py           # hand-written set, rules only
.venv/bin/python eval/run_hard.py --semantic
python packaging/build.py && packaging/build_deb.sh      # local Linux installer (PyInstaller)
```

```
src/claimcheck/  tui.py cli.py                  menu and commands
                 text.py entities.py retrieval.py verify.py omissions.py pipeline.py    engine
                 semantic.py                    optional NLI layer
                 api.py api_example.py static/  optional web server
                 data.py                        synthetic cases
eval/            run_hard.py hard_cases.py run_eval.py semantic_cases.py calibrate.py mimic.py
packaging/       build.py build_deb.sh claimcheck.iss build_pkg_macos.sh gen_third_party.py
tests/           unit, API, menu, semantic and regression tests
```

See [CONTRIBUTING.md](CONTRIBUTING.md) before opening a pull request.

</details>

## Prior art

- **Overlap metrics** (ROUGE, BLEU, BERTScore) measure similarity to a reference, not whether a claim is supported by the
  source, and do not catch a changed dose or a dropped negation.
- **NLI-based factual-consistency checkers** (for example SummaC and FactCC) judge sentence-level entailment with
  general-domain models. claimcheck runs typed clinical checks first and uses NLI only on what they leave clean.
- **LLM-as-judge** is flexible, but sends the note to a model, is not deterministic and is harder to audit. claimcheck
  stays local and explains each verdict with the source sentence it used.
- **MIMIC-IV-Note** is the public-access-by-credential corpus the evaluation harness targets.

## Contributing and security

- [CONTRIBUTING.md](CONTRIBUTING.md): setup, pull request checklist, the no-patient-data rule.
- [SECURITY.md](SECURITY.md): how to report a vulnerability, and the security model.
- [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md) · [CHANGELOG.md](CHANGELOG.md)

## License

claimcheck is licensed under the [Apache License 2.0](LICENSE). See [NOTICE](NOTICE). Installers bundle third-party
software under its own licenses, listed in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md); each installer ships the full
texts. The optional NLI model (`cross-encoder/nli-deberta-v3-xsmall`, Apache-2.0) is downloaded from the Hugging Face
Hub on demand and is not distributed with claimcheck. Using claimcheck does not make it a medical device: the license
disclaims all warranties, and the disclaimer at the top of this page applies.
