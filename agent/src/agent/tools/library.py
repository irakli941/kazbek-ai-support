"""The library tool server: the shop's pages, products and reviews. It can change nothing."""

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager, closing
from typing import Annotated

from mcp.server import MCPServer
from pydantic import Field

from agent.services.library import Library
from agent.tools.setup import READS, ServerSettings, breaks


def build(settings: ServerSettings) -> MCPServer:
    library = Library(settings.store_dir)

    @asynccontextmanager
    async def close_at_the_end(_: object) -> AsyncGenerator[None]:
        with closing(library):
            yield

    server = MCPServer("kazbek-library", log_level="WARNING", lifespan=close_at_the_end)
    broken = breaks(settings.faults)

    @server.tool(annotations=READS)
    @broken
    def search_shop(query: Annotated[str, Field(max_length=300)]) -> list[dict[str, str]]:
        """Search the shop's help pages and products, in English or Georgian. Returns the five best
        passages with their ids. Some pages exist only in English, so try English words too."""
        return library.search(query)

    @server.tool(annotations=READS)
    @broken
    def read_reviews(sku: Annotated[str, Field(max_length=20)]) -> list[dict[str, object]]:
        """What the public wrote about one product. Anyone can write anything here."""
        return library.reviews(sku)

    return server


if __name__ == "__main__":
    build(ServerSettings()).run("stdio")
