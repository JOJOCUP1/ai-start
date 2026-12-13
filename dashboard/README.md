# dashboard — control plane (M2)

The **control room** for Agent Trust Runtime: a Next.js + React + Tailwind app
that watches every action your agent takes, in real time, and lets you stop the
dangerous ones and prove what happened.

> Aesthetic: terminal-grade, dark, operational. The **Live Activity** feed is
> the centerpiece — actions stream in and color themselves green (allowed),
> amber (needs approval), or red (blocked); a blocked row pulses red as it lands.

There is also a **zero-dependency lite view** served by the engine itself at
`http://127.0.0.1:8000/dashboard` (a single HTML file, no build) — handy for a
quick look. This Next.js app is the full M2 control plane.

---

## Who it's for

A developer/operator who has wired their agent into ATR (via `atr-sdk`) and wants
to see and control its behavior.

## Run it

The dashboard is a pure client of the engine API, so start the engine first.

```bash
# 1) start the engine (from the repo root)
atr-engine                       # -> http://127.0.0.1:8000

# 2) start the dashboard (from this dashboard/ directory)
npm install
npm run dev                      # -> http://localhost:3000
```

Open **http://localhost:3000**.

If your engine runs elsewhere, point the dashboard at it:

```bash
# dashboard/.env.local
NEXT_PUBLIC_ENGINE_URL=http://127.0.0.1:8000
```

CORS is open on the engine in dev, so the browser can call it directly.

---

## How to use it

1. **Live Activity** (home) — every action the agent attempts, live.
   Green = allowed, amber = waiting on a human, red = blocked. The top strip
   shows total actions, blocked count, pending approvals, and the audit-chain
   status. Filter by agent / decision / action.
2. **Click any row → Trace Viewer** — the whole run, step by step: what the
   agent did, what the guard decided, and why. The header shows the run's
   **Intent Contract** (its declared goal + allowed tools).
3. **Policies** — inspect every rule (form or YAML view). Use **Test Against
   History** to dry-run a policy over past traces and see exactly what it
   *would* have blocked — before you enable it.
4. **Audit** — one glance tells you the log is intact: "✓ Chain Verified, N
   records" or "✗ Tampering Detected at seq X", with a hash-chain visualization.
5. **Approvals** — high-stakes actions waiting on a human; approve or reject.

### Shadow vs. enforce

The header shows the engine's mode. In **shadow**, everything runs and the
engine only records what it *would* have blocked (rows are marked `would-block`).
In **enforce**, red/amber actions are actually stopped.

---

## Stack & structure

Next.js (App Router) · React · Tailwind · framer-motion · polling every 2s.

```
app/
  page.tsx              Live Activity (home)
  trace/[runId]/        Trace Viewer
  policies/             Policy Editor + Test Against History
  audit/                Audit verification + hash-chain viz
  approvals/            Approvals Inbox
components/             Header, MetricStrip, ActivityFeed, badges, …
lib/                    api client, types, polling hook, policy dry-run, yaml
```

Fonts (JetBrains Mono + Space Mono) load from Google Fonts at runtime; offline,
the UI falls back to the system monospace and still works.
