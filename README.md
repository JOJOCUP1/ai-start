# ai-start

## გახსნა Windows-ზე

GitHub-ზე აირჩიე **Code → Download ZIP**. არქივი მთლიანად ამოიღე საქაღალდეში და იქიდან გახსენი პროექტი.

ორჯერ დააწკაპუნე OPEN.cmd-ზე. საჭიროა Node.js და npm. პირველ გაშვებაზე ფაილი დააყენებს საჭირო პაკეტებს. ბრაუზერში გახსენი ტერმინალში მითითებული ლოკალური მისამართი. სტატიკური ვერსიის სანახავად გახსენი VIEW.cmd.

**დამატებით**  
სერვისის სრული რეჟიმისთვის engine საქაღალდეში Python API-ც უნდა მუშაობდეს.

---

## თავდაპირველი ინსტრუქცია

# Agent Trust Runtime

A **privacy-first runtime layer** that an autonomous AI agent runs inside. It
checks every action *before* it executes, stops the dangerous ones, asks a human
when needed, and records a **tamper-evident** trail. All checks can run on a
**local LLM** — the customer's data never leaves their environment.

> The "brain" of the check is a **local model used as a judge, not a generator** —
> it *decides*, it doesn't *write*. That makes it fast, cheap, and
> privacy-friendly, and is the differentiator vs. generic eval dashboards.

This repository is the **build** (engineering). The business plan lives separately
in `agent-trust-runtime-plan.md`.

---

## What's in this repo (milestone M1)

M1 is intentionally small and **runs with nothing but Python** (no Docker, no
cloud):

- ✅ **Interceptor SDK** (`sdk-python/`) — a `@guard` decorator that wraps an
  agent's tool calls and executes them only when the engine says *allow*.
- ✅ **Policy engine** (`engine/`) — deterministic checks in the `<5ms` tier:
  **allow list, deny list, spend limit, rate limit**.
- ✅ **Intent Contract** — each run declares a goal + allowed scope; an action
  outside that scope is treated as drift / injection and blocked.
- ✅ **Tamper-evident audit** — every check appends a **SHA-256 hash-chained**
  record; `GET /audit/verify` proves the log was not edited.
- ✅ **Shadow mode by default** — verdicts are recorded but never enforced until
  you flip to `enforce`, so a design partner runs at **zero risk**.
- ✅ Human-in-the-loop **approval** storage + endpoints (full pause/resume is M3).
- ✅ A runnable **money-transfer demo** and **25 tests**.

The full feature set and roadmap are at the [bottom](#roadmap).

---

## Quickstart (no Docker)

Requirements: Python 3.11+ (developed on 3.14).

```bash
# 1. create a venv and install both packages
python -m venv .venv
# Windows:  .venv\Scripts\Activate.ps1     macOS/Linux:  source .venv/bin/activate
pip install -e engine[dev] -e sdk-python[dev]

# 2. run the tests (engine + sdk)
pytest                       # 31 passed

# 3. run the end-to-end demo (in-process, no server needed)
python examples/money_transfer_demo.py

# 4. or run the engine as a service
atr-engine                   # http://127.0.0.1:8000
```

Then open the **dashboard** in a browser — a visual control plane the engine
serves itself (no extra setup):

- **http://127.0.0.1:8000/dashboard** — live activity, approvals, policies, and
  "Try it" buttons to fire test actions and watch verdicts land
- http://127.0.0.1:8000/docs — interactive API

### What the demo shows

```
VERDICTS in 'shadow' mode                 VERDICTS in 'enforce' mode
  transfer EUR 100   -> allow  (runs)       transfer EUR 100   -> allow   (runs)
  transfer EUR 5000  -> would_block (runs)  transfer EUR 5000  -> needs_approval (STOP)
  delete_account     -> would_block (runs)  delete_account     -> block   (STOP)

TAMPER-EVIDENT AUDIT
  verify (untouched): ok=True   verified 9 records
  ...edit one record directly in the DB...
  verify (after edit): ok=False  hash mismatch at seq 1: record was modified
```

---

## How it works

```
            ┌─────────────────────────── customer environment ───────────────────────────┐
   agent    │   atr-sdk                 atr-engine                                          │
  tool call │  ┌─────────┐  POST/check ┌───────────────────────────────────────────────┐  │
 ──────────▶│  │ @guard  │ ───────────▶│ 1. Intent scope   2. deny  3. allow            │  │
            │  │         │             │ 4. spend limit    5. rate limit   (<5ms)       │  │
   result   │  │ allow?  │◀─────────── │           │                                    │  │
  ◀─────────│  └─────────┘  verdict    │           ▼                                    │  │
            │      │                   │   local-LLM judge (M4, on suspicion only)      │  │
            │      │ allowed→run        │           │                                    │  │
            │      │ blocked→raise      │           ▼                                    │  │
            │      ▼                   │   append SHA-256 hash-chained audit record     │  │
            │   (your tool)            └───────────────────────────────────────────────┘  │
            └──────────────────────────────────────────────────────────────────────────────┘
                                          Postgres · Redis · (Ollama judge) — all local
```

The SDK never decides anything itself — it asks the engine and obeys. The engine
runs the **fast deterministic tier first** and (from M4) only escalates to the
local-LLM judge when an action looks suspicious or high-stakes.

---

## Policies

Plain YAML (see [`policies/default.yaml`](policies/default.yaml)). Four rule
types in M1:

```yaml
mode: shadow            # shadow (log only) | enforce ; overridden by ATR_MODE or per-request
policies:
  - id: deny-dangerous          # never run these
    type: deny_list
    tools: [drop_database, disable_logging, exfiltrate_data]
    severity: critical

  - id: allowed-tools           # only these may run at all
    type: allow_list
    tools: [money_transfer, send_email, read_file, lookup_invoice]

  - id: transfer-spend-limit    # "never transfer EUR 1000+ without approval"
    type: spend_limit
    tool: money_transfer
    amount_field: amount
    limit: 1000
    window: per_run             # per_run | per_minute | per_hour | per_day
    on_exceed: needs_approval   # block | needs_approval

  - id: global-rate-limit
    type: rate_limit
    max_actions: 20
    window: per_minute
    on_exceed: block
```

When several rules match, the **worst verdict wins** (`block` > `needs_approval`
> `allow`). The deciding rule and all matches are recorded on the audit record.

---

## Shadow vs. enforce

| engine verdict   | shadow mode (default)        | enforce mode               |
|------------------|------------------------------|----------------------------|
| `allow`          | runs                         | runs                       |
| `needs_approval` | runs, recorded `would_block` | `ApprovalRequired` raised  |
| `block`          | runs, recorded `would_block` | `ActionBlocked` raised     |

Set the mode three ways (highest priority first): per request (`mode` in the
`/check` body or `TrustRuntime(mode=...)`), `ATR_MODE` env var, or the policy
file's `mode:`.

---

## Tamper-evident audit

Each record's hash covers its own content **plus the previous record's hash**:

```
hash(n) = SHA256( canonical_json( fields(n) + prev_hash=hash(n-1) ) )
```

So editing, reordering, or deleting any record breaks every hash after it.
`GET /audit/verify` recomputes the chain and reports the first break — exactly
what a regulated customer needs to prove what the agent did.

---

## HTTP API

| Method & path          | Purpose                                            |
|------------------------|----------------------------------------------------|
| `POST /check`          | evaluate an action → `allow` / `block` / `needs_approval` |
| `POST /intent`         | register a run's Intent Contract (goal + scope)    |
| `GET  /intent/{run_id}`| fetch a contract                                   |
| `POST /approve`        | resolve a pending approval                         |
| `GET  /approvals`      | list approvals (filter by `status`)                |
| `GET  /traces`         | list audit records (filter by agent/run/action)    |
| `GET  /traces/{run_id}`| ordered actions for one run                        |
| `GET  /audit/verify`   | verify the hash-chain integrity                    |
| `GET  /policies`       | show loaded policies + active mode                 |
| `GET  /health`         | liveness + mode                                    |

Full interactive schema at `/docs` when the engine is running.

---

## Repo layout

```
agent-trust-runtime/
├── sdk-python/        # Interceptor SDK (the @guard decorator)
├── engine/            # FastAPI: policy eval, intent, approval, audit
│   └── atr_engine/
│       ├── policy/    # deterministic rules (+ local-LLM guard hook, M4)
│       ├── intent/    # Intent Contract store
│       ├── approval/  # human-in-the-loop
│       └── audit/     # hash-chained trace store
├── local-llm/         # Ollama config + judge prompts (M4 scaffolding)
├── dashboard/         # control plane — index.html served at /dashboard (Next.js: M2+)
├── policies/          # example policy files (YAML)
├── examples/          # runnable money-transfer demo
├── docker/            # docker-compose self-host stack
└── README.md
```

## Tech stack

Python + FastAPI engine · Python SDK · SQLAlchemy (SQLite for dev, **Postgres**
in Docker) · Redis counters (in-memory fallback) · Ollama judge (M4) ·
Next.js dashboard (M2). Everything self-hosts via `docker compose`.

---

## Roadmap

Legend: ✅ shipped in M1 · ⏳ later.

| # | Feature | v1? |
|---|---------|-----|
| 1 | **Intent Contract** — actions checked against a declared goal/scope | ✅ (deterministic) |
| 2 | **Local-LLM Semantic Guard** — judge "is this suspicious / on-mission?" | ⏳ M4 |
| 3 | Second-Opinion Cross-check (independent model) | ⏳ |
| 4 | **Deterministic Replay** — capture inputs/outputs to re-run a session | ✅ capture |
| 5 | Pre-flight Simulation (dry-run in a mock env) | ⏳ |
| 6 | **Blast-radius Circuit Breaker** (auto freeze on N anomalies) | ⏳ M5 |
| 7 | Reversibility Classification (+ compensating undo) | ⏳ |
| 8 | **Tamper-evident Audit** (hash-chained) | ✅ |
| 9 | NL Policy Authoring (write rules in English) | ⏳ |
| 10| Model-drift Alerts | ⏳ |

**Build order:** M1 interceptor + deterministic policy + audit ✅ · M2 dashboard ·
M3 human-in-the-loop approval · M4 local-LLM guard + intent semantics ·
M5 circuit breaker + shadow toggle · M6 self-host + RBAC. **v1 = M1–M5**, shadow
mode on by default everywhere.

## License

Apache-2.0.

