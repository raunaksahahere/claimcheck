# Changelog

All notable changes are recorded here. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and
the project uses [semantic versioning](https://semver.org/). claimcheck is a research prototype; expect changes.

## [Unreleased]

### Added
- Apache-2.0 license, NOTICE, third-party license notices, Contributor Covenant code of conduct, contributing guide and
  security policy.
- Banner and restructured README; `docs/EVALUATION.md` and `docs/limitations.md` hold the full results and limits.

## [0.2.0] - 2026-12-20

### Added
- Optional semantic layer: an NLI cross-encoder (ONNX Runtime, CPU) that judges claims the rules left clean and reports
  `SEMANTIC` issues. Off by default, falls back to rules only with a notice if the extra or the model is missing.
  `pip install "claimcheck[semantic]"`; `--semantic` on the CLI; `semantic` field on `POST /api/check`.
- Interactive numbered menu: `claimcheck` with no arguments in a terminal.
- Installers: `.deb`, Windows setup `.exe` (adds to PATH) and macOS `.pkg`, built by the release workflow.
- Dockerfile, CI (tests, evals, semantic job, Docker smoke test).
- `eval/semantic_cases.py` (held-out meaning-level set), `eval/calibrate.py` (threshold sweep), `eval/mimic.py`
  (MIMIC-IV-Note harness, never run on real data).

### Changed
- The web interface and API are an optional extra: `pip install "claimcheck[web]"`.
- The core package has no runtime dependencies.

## [0.1.0]

First version: rules engine (segmentation, entity extraction, BM25 retrieval, typed verification, omissions),
synthetic and hand-written evaluations, CLI, HTTP API and web UI.
