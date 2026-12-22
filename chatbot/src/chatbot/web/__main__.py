"""Starts the page: `uv run chatbot`."""

import logging

import uvicorn

from chatbot.services.on_this_computer import shop_assistant
from chatbot.services.settings import Settings
from chatbot.web.app import create_app


def main() -> None:
    logging.basicConfig(level=logging.INFO)
    settings = Settings()
    app = create_app(shop_assistant(settings), settings)
    # No access log: it would keep visitors' addresses, which we promise not to.
    uvicorn.run(app, host="127.0.0.1", port=settings.port, access_log=False)


if __name__ == "__main__":
    main()
