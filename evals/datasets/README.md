# Evaluation Datasets

This directory contains local sample datasets used to validate CreditFlow's evaluation framework shape.

Current scope:
- deterministic JSON fixtures only
- no production benchmark claims
- no live model or external API dependency

`sample_underwriting_cases.json` is intentionally small and runnable in local development. It exists to validate:
- memo completeness checks
- citation presence checks
- schema conformance checks
- critic issue detection checks

It does not represent a production benchmark suite.

