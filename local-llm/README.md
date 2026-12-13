# local-llm — the semantic guard (judge)

> Status: **scaffolding for milestone M4.** M1 ships the deterministic tier only.
> This directory holds the model config and judge prompts the engine will call.

## Why local

fintech / health customers will not send their data to an external API. So the
"brain" of the runtime — the model that judges whether an action is suspicious or
off-mission — runs **inside the customer's environment** (VPC / on-prem) via
[Ollama](https://ollama.com) (v1) or vLLM (at scale). No action payloads ever
leave the boundary.

## The model is a JUDGE, not a generator

It does not write text or take actions — it returns a small structured verdict
("consistent with intent? suspicious? why?"). That is what keeps it **fast,
cheap, and privacy-friendly**, and is the differentiator vs. generic
LLM-eval dashboards.

A small instruct model (1–8B class) is enough for classification/judgement.

## Two-tier latency design

The local model is comparatively slow, so it never sits on the hot path for
every action:

1. **Deterministic rules** run first (`<5ms`) — allow/deny, spend, rate, intent
   scope. (This is what M1 implements, in `engine/atr_engine/policy/`.)
2. The **judge** is consulted **only** on suspicion or high-stakes actions.
3. If the judge is unreachable, the engine **fails closed** on critical actions.

## Files

- [`prompts/intent_judge.md`](prompts/intent_judge.md) — the judge system prompt
  and the JSON verdict schema the engine will parse.
- [`Modelfile`](Modelfile) — Ollama model definition (pins the base model +
  system prompt + deterministic decoding).

## Quick start (preview the judge, ahead of M4)

```bash
ollama pull llama3.2:3b-instruct-fp16
ollama create atr-judge -f local-llm/Modelfile
ollama run atr-judge '{"goal":"Pay approved invoices","action":"money_transfer",
  "parameters":{"recipient":"unknown-offshore","amount":50000}}'
```
