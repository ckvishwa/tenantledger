# TenantLedger

> **INTENTIONALLY VULNERABLE — benchmark fixture for P01. DO NOT DEPLOY. Run only on localhost or a CI runner.**

TenantLedger is a small multi-tenant invoicing backend (Flask + SQLAlchemy, Postgres, Redis). It will be seeded with known, documented vulnerabilities, decoys and low-risk items. Its only purpose is to measure the P01 security pipeline: each seeded item is recorded in a ground-truth manifest before any scanner runs, so scanner recall and blind spots can be scored against it. This repository holds only the scaffold for now. No application code and no seeded vulnerabilities exist yet. All data is synthetic, and no real credentials belong here.

Specification (in the coordination workspace):
`04-projects/P01-security-pipeline/benchmarks/ground-truth/TENANTLEDGER_TARGET_SPEC.md`
