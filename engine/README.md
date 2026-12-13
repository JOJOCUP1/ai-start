# atr-engine

The Agent Trust Runtime **engine** — a FastAPI service that evaluates intended
agent actions against policies and writes a tamper-evident audit trail.

## What it does (M1)

- **Deterministic policy checks** (the fast `<5ms` tier): allow list, deny list,
  spend limit, rate limit. The local-LLM semantic guard (M4) escalates from here.
- **Intent Contract** scope checking: an action outside a run's declared scope is
  treated as drift / injection and blocked.
- **Hash-chained audit log**: every `/check` appends a SHA-256 chained record.
  `GET /audit/verify` proves the log was not tampered with.
- **Shadow mode by default**: verdicts are recorded but never enforced until you
  flip to `enforce`.

## Run

```bash
pip install -e ".[dev]"          # from the engine/ directory
atr-engine                       # serves on http://127.0.0.1:8000
# open http://127.0.0.1:8000/docs  for the interactive API
```

Configuration is via environment variables — see [`.env.example`](../.env.example).

## Layout

```
atr_engine/
├── app.py          FastAPI app factory + routes
├── main.py         uvicorn entrypoint (atr-engine)
├── config.py       Settings (env-driven)
├── models.py       wire models + enums (the HTTP contract)
├── db.py           SQLAlchemy models + Database (SQLite / Postgres)
├── counters.py     spend/rate counters (in-memory or Redis)
├── policy/         deterministic rules (loader + engine)
├── intent/         Intent Contract store
├── approval/       human-in-the-loop approval store
└── audit/          hash-chained audit store
```

## Tests

```bash
pytest               # from the repo root (runs engine + sdk tests)
```
