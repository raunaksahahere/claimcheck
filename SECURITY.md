# Security policy

## Reporting a vulnerability

Please do not open a public issue. Use GitHub's private vulnerability reporting for this repository (Security tab,
"Report a vulnerability"). Include the version, a description and steps to reproduce. Expect an acknowledgement within
a week. This is a small research project maintained by one person, so there is no guaranteed fix time.

## Supported versions

| Version | Supported |
|---|---|
| 0.2.x | yes |
| 0.1.x | no |

## Security model in brief

- claimcheck runs locally. The CLI and the library make no network calls. The only network access is the optional
  semantic check downloading its model from the Hugging Face Hub the first time you turn it on. Note text is never sent
  anywhere.
- The optional web/API server (`claimcheck serve`, the Docker image) has **no authentication, no rate limiting and no
  TLS**. It binds to `127.0.0.1` by default. Do not expose it to a network as is; put it behind an authenticating
  reverse proxy.
- The server does not log request bodies. Keep it that way if you add logging: summaries and notes can be sensitive.
- Inputs are length-limited (60,000 characters per field). The engine is pure Python on strings; it does not execute
  note content.
- Release installers are **unsigned**. Verify downloads from the GitHub release page of this repository.

## Out of scope

- Clinical correctness. claimcheck is not a medical device and a clean report does not mean a summary is safe.
- Handling of real patient data. Do not use it on identifiable data without your own privacy and compliance review.
