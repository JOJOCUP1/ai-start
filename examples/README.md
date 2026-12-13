# examples

## `money_transfer_demo.py`

A self-contained walkthrough of milestone M1. It boots the engine **in-process**
(no Docker, no server, no network) and drives it through the SDK like a real
agent, showing:

- an action **allowed** vs **blocked** by the spend-limit policy,
- **shadow** mode (records what it would block) vs **enforce** mode (blocks),
- the **Intent Contract** rejecting an out-of-scope action,
- the **`@guard` decorator** intercepting real calls,
- the **hash-chained audit log** catching a tampered record.

```bash
# from the repo root, with the project venv active / on PATH
python examples/money_transfer_demo.py
```

No setup beyond installing the two packages (`pip install -e engine -e sdk-python`).
