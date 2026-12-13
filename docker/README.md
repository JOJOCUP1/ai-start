# docker — self-host stack

Runs the whole runtime locally with one command. Requires Docker + the Compose
plugin.

```bash
cd docker
docker compose up --build
```

| Service  | URL                      | Notes                                   |
|----------|--------------------------|-----------------------------------------|
| engine   | http://localhost:8000    | API + `/docs`                           |
| postgres | localhost:5432           | `atr` / `atr`                           |
| redis    | localhost:6379           | spend/rate counters                     |
| minio    | http://localhost:9001    | `atr` / `atrsecret` (payloads, M2+)     |
| ollama   | http://localhost:11434   | local judge model (M4)                  |

The engine container defaults to **shadow mode**. Set `ATR_MODE=enforce` in the
`engine` service to enforce.

> Docker is **not** required for development — the engine runs on SQLite +
> in-memory counters with `atr-engine`, and the tests/demo need nothing but the
> Python venv. This stack is the production-shaped path.
