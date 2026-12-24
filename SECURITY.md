# Security Policy

Rattle Payment Guard is a local simulator for agent payment decisions. It moves no real
money, but it is published as a reference design for payment authorization, so bugs that
let a payment be admitted when the rules say it must not are treated as security issues.

## Supported versions

Only the latest commit on `main` is supported. There are no maintained release branches.

## Reporting a vulnerability

Please report privately through GitHub's private vulnerability reporting:
https://github.com/asdat/rattle-payment-guard/security/advisories/new

Do not open a public issue for a suspected vulnerability. Include the affected file and
line, the inputs (policy JSON, CLI commands or `step` arguments) and the observed versus
expected decision. A failing unit test or Z3 query is the most useful reproducer.

## What to expect

- Acknowledgement within 7 days.
- An assessment (accepted, needs more information, or out of scope) within 14 days.
- For accepted reports, a fix with a regression test on `main` and a published advisory.
  Credit is given unless you ask otherwise.

See [.oss-scanner/threat_model.md](.oss-scanner/threat_model.md) for what is in and out of scope.
