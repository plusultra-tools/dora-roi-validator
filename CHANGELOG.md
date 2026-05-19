# Changelog

All notable changes to dora-roi-validator are documented here.
Format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/).

---

## [Unreleased]

### Planned

- Full 116-check rule set loaded from `data/eba_rules_2026.yaml` (current v0.0.1 ships 3 representative checks).
- xBRL-CSV native parser (currently CSV-only).
- GLEIF external validity lookup with `--strict-lei`.
- Remediation-priority report (`--triage`).

---

## [0.0.1] - 2026-05-19

### Added

- Initial alpha. Engine + 3 representative checks (LEI format, mandatory fields, parent-undertaking link).
- CLI `dora-roi check <register.csv>` with `--output JSON`, `--report-md`, `--rule-set 2026`.
- Verbatim rule text in every violation report (per Commission Implementing Regulation (EU) 2024/2956 references).
- pytest suite covering check engine, parser, CLI.
