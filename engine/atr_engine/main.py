"""Console entrypoint: ``atr-engine`` / ``python -m atr_engine.main``."""

from __future__ import annotations

from .app import create_app
from .config import Settings


def main() -> None:
    import uvicorn

    settings = Settings.from_env()
    app = create_app(settings)
    print(
        f"[atr] Agent Trust Runtime engine — mode={settings.mode} "
        f"db={settings.database_url} policies={settings.policy_file}"
    )
    uvicorn.run(app, host=settings.host, port=settings.port)


if __name__ == "__main__":
    main()
