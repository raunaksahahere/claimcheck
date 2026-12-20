# Contributing

Thanks for looking at claimcheck. It is a research prototype for checking LLM-written clinical summaries against their
source notes, so the most useful contributions are cases it gets wrong:

- a clean summary claim it flags (false alarm), or a wrong claim it passes (miss), as a de-identified or invented example
- paraphrase and abbreviation patterns that break the rules engine
- results from running `eval/mimic.py` on MIMIC-IV-Note, if you have credentialed access

By taking part you agree to follow the [Code of Conduct](CODE_OF_CONDUCT.md).

## Ground rules

- **Never commit patient data.** No real notes, no MIMIC-IV text, no output from a real note. Examples must be invented
  or fully de-identified. This is the one rule that is not negotiable.
- **Measure before you claim.** A number in the docs must come from a script in `eval/` and be reproducible. If a result
  is bad, publish it with the explanation. Do not tune a test set to make a number better, and say when a set was
  used for tuning.
- **Do not claim clinical accuracy.** The README and docs say what the tool flags, not that a summary is safe.
- **Rules before models.** Exact checks on numbers, doses, dates and negation come first; the NLI layer only judges what
  the rules left clean and must never override a rules `contradicted`.

## Development setup

```bash
git clone https://github.com/raunaksahahere/claimcheck && cd claimcheck
python3 -m venv .venv && .venv/bin/pip install -e ".[dev]"     # add ,semantic for the NLI layer
.venv/bin/pytest -q
.venv/bin/python eval/run_hard.py [--semantic]
```

Python 3.10 or newer. The semantic tests skip themselves when the model is not installed.

## Before you open a pull request

1. `pytest -q` passes, and `python eval/run_hard.py` still reports 0 false alarms on the clean claims.
2. If you changed the rules, the semantic layer or its thresholds, re-run the evals with and without `--semantic` and put
   the before and after numbers in the pull request.
3. If you added a case to `eval/hard_cases.py` or `eval/semantic_cases.py`, write the expected labels from clinical truth
   **before** running the engine on it.
4. If the change is visible to users (a command, menu item, flag, report field, default, or message), add a line under
   `## [Unreleased]` in `CHANGELOG.md`.
5. If you added a dependency, check its license is compatible with Apache-2.0 and regenerate
   `THIRD_PARTY_NOTICES.md` with `python packaging/gen_third_party.py --summary > THIRD_PARTY_NOTICES.md`.

## Commit messages

Short imperative subject, for example `Fix dose check for tablets per day`. Explain the why in the body when it is not obvious.

## Reporting bugs and security issues

Use the issue templates for bugs and feature requests. For a security problem, do **not** open a public issue; see
[SECURITY.md](SECURITY.md).

## License of contributions

claimcheck is licensed under the [Apache License 2.0](LICENSE). Under section 5 of that license, any contribution you
intentionally submit for inclusion is licensed under the same terms, with no additional terms or conditions, unless you
state otherwise in writing. You confirm you have the right to submit it. There is no contributor license agreement to sign.
