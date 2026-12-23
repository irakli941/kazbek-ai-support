"""Starts the page: `uv run agent`."""

import logging

import uvicorn

from agent.services.files import load_shop
from agent.services.runner import Agent
from agent.services.settings import Settings
from agent.services.visits import Visits
from agent.web.app import create_app


def main() -> None:
    logging.basicConfig(level=logging.INFO)
    settings = Settings()
    models = settings.models()
    if not models:
        message = "No model to ask. Set GEMINI_API_KEY, Cloudflare's two settings or GATEWAY_URL."
        raise SystemExit(message)
    shop = load_shop(settings.store_dir)
    agent = Agent(models, shop, settings.store_dir, settings.gateway, settings.agent_faults)
    visits = Visits(settings.visits_dir, shop, settings.keep_days)
    uvicorn.run(create_app(agent, visits, settings.hosts), host="127.0.0.1", port=settings.port)


if __name__ == "__main__":
    main()
