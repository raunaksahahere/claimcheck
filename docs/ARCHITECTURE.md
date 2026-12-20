# claimcheck: architecture

## Base goal
Given a **source clinical note** and an **LLM-generated summary** of it, flag every summary claim that is
unsupported or contradicted by the source, and every safety-critical source item the summary omits.
Show the evidence for each verdict. Prefer saying "unsupported" over guessing.

## Non-goals (v0.1)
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
6. **Report** (`pipeline.py`): JSON report with claims, verdicts, issues, evidence and summary counts.

## Why rules first
Numbers, doses, dates and negations are where clinical summaries do the most damage, and exact checks on them are
cheap, deterministic and explainable. A learned NLI/LLM judge for paraphrase-level claims is a planned layer
(v0.2) behind the same `Issue` interface.

## Evaluation (`eval/`)
`claimcheck.data` generates synthetic notes, faithful summaries, and summaries with labelled injected errors.
`eval/run_eval.py` reports claim-level precision/recall/F1, per-type recall, omission recall and false-positive rate
against a lexical-overlap baseline. Synthetic and templated, so numbers are optimistic. See README limitations.

## Interfaces
- Library: `claimcheck.check(source, summary) -> Report`
- CLI: `claimcheck check --source s.txt --summary m.txt`
- HTTP: `POST /api/check`, UI at `/`

## Roadmap
- v0.1 rules engine, synthetic eval, API + UI (this release)
- v0.2 NLI model (ONNX, CPU) for paraphrase-level support; optional LLM judge
- v0.3 MIMIC-IV evaluation once credentialed access is granted
