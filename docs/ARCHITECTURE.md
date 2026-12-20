# claimcheck: architecture (v0.2)

## Base goal
Given a **source clinical note** and an **LLM-generated summary** of it, flag every summary claim that is
unsupported or contradicted by the source, and every safety-critical source item the summary omits.
Show the evidence for each verdict. Prefer saying "unsupported" over guessing.

## Non-goals
Not a diagnostic tool. Not validated on real patient data. No PHI leaves the machine.

## Pipeline
1. **Segment** (`text.py`): split the summary into claims (sentence/clause spans, with character offsets for UI
   highlighting) and the source into evidence sentences.
2. **Extract** (`entities.py`): medications (lexicon + drug-suffix patterns) with dose, frequency and status
   (started/continued/stopped); measurements; durations; dates; ages; negation scope.
3. **Retrieve** (`retrieval.py`): BM25 over source sentences, unioned with any sentence that mentions a
   medication named in the claim.
4. **Verify** (`verify.py`): per-claim typed checks against the evidence:
   MEDICATION, DOSE, NUMERIC, TEMPORAL, NEGATION, UNSUPPORTED_FACT. Each issue is `contradicted`
   (source says otherwise) or `unsupported` (source says nothing).
5. **Omissions** (`omissions.py`): discharge medications, allergies and follow-up in the source that the summary
   never mentions.
6. **Semantic** (`semantic.py`, optional, off by default): an NLI cross-encoder judges claims the rules left clean.
   See below.
7. **Report** (`pipeline.py`): JSON report with claims, verdicts, issues, evidence, summary counts and a `semantic`
   block (`requested`, `active`, `model`, `notice`).

## Semantic layer (v0.2)
- Model: `cross-encoder/nli-deberta-v3-xsmall` run with ONNX Runtime on CPU (`pip install -e ".[semantic]"`).
  Override with `CLAIMCHECK_NLI_MODEL` (repo id or local dir) and `CLAIMCHECK_NLI_ONNX`. Loaded lazily, once.
- Input: the claim plus its retrieved evidence sentences (each alone, and all joined). Output:
  entailment / contradiction / neutral with a probability.
- Runs only on claims with no contradiction and no typed issue (a lexical-only `UNSUPPORTED_FACT` is allowed).
  It never changes or removes a rules issue, so a rules `contradicted` can never be overridden.
- Contradiction with p >= `CLAIMCHECK_NLI_CONTRA` (0.99) becomes a `SEMANTIC` / `contradicted` issue.
  Neutral with p >= `CLAIMCHECK_NLI_NEUTRAL` (0.999) becomes `SEMANTIC` / `unsupported`. Neutral is noisy because
  retrieval gives the model partial evidence, so that threshold is deliberately close to off.
- Fallback: if `onnxruntime`/`tokenizers`/`huggingface_hub` or the model files are missing (or offline and
  uncached), the engine returns rules-only results and `report["semantic"]["notice"]` says why. No error.
- Interfaces: `check(..., semantic=True)`, CLI `--semantic/--no-semantic`, `POST /api/check {"semantic": true}`,
  and a checkbox in the UI.

## Why rules first
Numbers, doses, dates and negations are where clinical summaries do the most damage, and exact checks on them are
cheap, deterministic and explainable. The NLI layer (v0.2) handles paraphrase-level and meaning-level claims behind the same `Issue` interface,
only where the rules found nothing.

## Evaluation (`eval/`)
`claimcheck.data` generates synthetic notes, faithful summaries, and summaries with labelled injected errors.
`eval/run_eval.py` reports claim-level precision/recall/F1, per-type recall, omission recall and false-positive rate
against a lexical-overlap baseline. Synthetic and templated, so numbers are optimistic. See README limitations.

## Interfaces
- Default: `claimcheck` opens a numbered menu (`tui.py`); `claimcheck check ...` for scripts.
- Library: `claimcheck.check(source, summary) -> Report`
- CLI: `claimcheck check --source s.txt --summary m.txt`
- HTTP: `POST /api/check`, UI at `/`

## Roadmap
- v0.1 rules engine, synthetic eval, API + UI
- v0.2 optional NLI layer (ONNX, CPU) with graceful fallback (this release)
- v0.3 run `eval/mimic.py` on MIMIC-IV-Note once credentialed access is granted; fix lexical false alarms on paraphrases
  (let strong NLI entailment clear a lexical-only flag); re-calibrate thresholds on more labelled errors
- later: optional LLM judge; fine-tune an NLI model on clinical text; spelled-out numbers, RxNorm vocabulary
