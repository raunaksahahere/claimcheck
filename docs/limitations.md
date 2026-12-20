# Limitations

Read this before relying on a clean report. claimcheck flags text that disagrees with, or is not supported by,
the source. It does not prove a summary is safe, and a human must review every output.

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

