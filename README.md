# TenantLedger

> **INTENTIONALLY VULNERABLE — benchmark fixture for P01. DO NOT DEPLOY. Run only on localhost or a CI runner.**

TenantLedger is a small multi-tenant invoicing backend (Flask + SQLAlchemy, Postgres, Redis). It will be seeded with known, documented vulnerabilities, decoys and low-risk items. Its only purpose is to measure the P01 security pipeline: each seeded item is recorded in a ground-truth manifest before any scanner runs, so scanner recall and blind spots can be scored against it. The current tree is the clean skeleton: no seeded vulnerabilities yet. All data is synthetic, and no real credentials belong here.

Specification (in the coordination workspace):
`04-projects/P01-security-pipeline/benchmarks/ground-truth/TENANTLEDGER_TARGET_SPEC.md`

## Run locally

```sh
cp .env.example .env    # then replace every placeholder
docker compose up --build
curl http://127.0.0.1:8000/health
```

The placeholders in `.env.example` look like this (replace every value — never commit real ones):

```
POSTGRES_PASSWORD=replace-me
REDIS_PASSWORD=replace-me
STRIPE_KEY=sk_live_XXXXXXXXXXXXXXXX
```

Create a tenant with an admin user, then log in:

```sh
docker compose exec app flask --app app create-tenant "Acme Ltd" admin@acme.example
curl -X POST http://127.0.0.1:8000/auth/login -H 'Content-Type: application/json' \
     -d '{"email": "admin@acme.example", "password": "<the password you chose>"}'
```

## Tests

Happy-path tests only, run inside the dev image:

```sh
docker compose --profile test run --rm tests
```

## Layout

| Path | Contents |
|---|---|
| `app/` | Flask app factory, models, routes, services |
| `tests/` | pytest happy-path tests |
| `infra/terraform/` | S3, IAM role and security groups (never applied) |
| `infra/k8s/` | Deployment and migration Job (never applied) |
