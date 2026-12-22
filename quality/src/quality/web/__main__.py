"""Starts the gateway and its dashboard: `uv run quality`."""

import logging

import uvicorn

from quality.services.gateway import Gateway
from quality.services.judge import Judge
from quality.services.measured import load_measured
from quality.services.models import Models
from quality.services.settings import Settings
from quality.services.traces import Traces
from quality.web.app import create_app


def main() -> None:
    logging.basicConfig(level=logging.INFO)
    settings = Settings()
    traces = Traces(settings.data_dir / "traces.db")
    gateway = Gateway(settings, traces, Models(settings))
    judge = Judge(gateway, traces, settings.judge_share)
    app = create_app(settings, gateway, judge, traces, load_measured())
    # No access log: it would keep visitors' addresses.
    uvicorn.run(app, host="127.0.0.1", port=settings.port, access_log=False)


if __name__ == "__main__":
    main()
