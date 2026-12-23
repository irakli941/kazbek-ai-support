"""The orders tool server: one process, one customer. Started by the agent, or by any MCP client:
see the README."""

import secrets
from collections.abc import Callable
from functools import wraps
from typing import Annotated, Literal

from mcp.server import MCPServer
from mcp.server.mcpserver import AcceptedElicitation, Context, Elicit, ElicitationResult, Resolve
from mcp.server.mcpserver.exceptions import ToolError
from pydantic import BaseModel, Field

from agent.core.policy import Handover, Item, RefusedError, ReturnReason
from agent.core.shop import DiscountKind
from agent.services.database import Database
from agent.services.files import load_shop
from agent.services.orders import OrderDesk, Plan, ReturnRequest, clean
from agent.services.toolbox import KEY
from agent.tools.setup import CHANGES, READS, ServerSettings, breaks

OrderId = Annotated[str, Field(description="Such as NO-1001", max_length=20)]
Topic = Literal["warranty", "damaged_or_lost", "late_parcel", "price_match", "other"]
Answer = dict[str, object]


class ReturnItem(BaseModel):
    sku: Annotated[str, Field(description="From get_order", max_length=20)]
    quantity: Annotated[int, Field(ge=1, le=100)] = 1


class Yes(BaseModel):
    agree: bool


Said = ElicitationResult[Yes]


def explains[**P, R](tool: Callable[P, R]) -> Callable[P, R]:
    """The shop's refusals reach the model as they are. Any other error stays in the server log."""

    @wraps(tool)
    def explained(*args: P.args, **kwargs: P.kwargs) -> R:
        try:
            return tool(*args, **kwargs)
        except RefusedError as error:
            raise ToolError(str(error)) from error

    return explained


def _agreed(said: Said) -> None:
    if not isinstance(said, AcceptedElicitation) or not said.data.agree:
        message = "The customer said no. Nothing was changed."
        raise ToolError(message)


def build(settings: ServerSettings) -> MCPServer:  # noqa: C901 - one short function per tool
    shop = load_shop(settings.store_dir)
    desk = OrderDesk(
        Database(settings.database),
        shop,
        shop.customers[settings.customer],
        settings.conversation,
        settings.lang,
    )
    server = MCPServer("kazbek-orders", log_level="WARNING")
    broken = breaks(settings.faults)
    process = secrets.token_hex(8)

    def key_of(ctx: Context) -> str:
        """The same key twice is one change, not two. Another MCP client sends none, and numbers its
        requests from one again each time it connects."""
        meta = ctx.request_context.meta or {}
        return str(meta.get(KEY) or f"{process}/{ctx.request_id}")

    def ask(ctx: Context, plan: Callable[[], Plan]) -> Yes | Elicit[Yes]:
        if desk.already_done(key_of(ctx)):
            return Yes(agree=True)
        return Elicit(plan().question, Yes)

    @server.tool(annotations=READS)
    @broken
    @explains
    def list_orders() -> list[Answer]:
        """All orders of the customer in this chat, newest first."""
        return desk.list_orders()

    @server.tool(annotations=READS)
    @broken
    @explains
    def get_order(order_id: OrderId) -> Answer:
        """One order: items, prices paid, payment, delivery, discount, returns and refunds."""
        return desk.get_order(order_id)

    @server.tool(annotations=READS)
    @broken
    @explains
    def track_parcel(order_id: OrderId) -> Answer:
        """Where the parcel is and when it should arrive."""
        return desk.track_parcel(order_id)

    @server.tool(annotations=READS)
    @broken
    @explains
    def check_return(order_id: OrderId) -> Answer:
        """Whether each item of an order can still be returned, until which day, and why not."""
        return desk.check_return(order_id)

    def return_request(  # noqa: PLR0913, PLR0917 - the tool's own arguments
        order_id: str,
        items: list[ReturnItem],
        reason: ReturnReason,
        unused_with_tags: bool,  # noqa: FBT001 - see above
        handover: Handover,
        bank_account: str | None,
    ) -> ReturnRequest:
        wanted = tuple(Item(item.sku, item.quantity) for item in items)
        return clean(
            ReturnRequest(order_id, wanted, reason, unused_with_tags, handover, bank_account)
        )

    @explains
    def ask_return(  # noqa: PLR0913, PLR0917 - see return_request
        ctx: Context,
        order_id: str,
        items: list[ReturnItem],
        reason: ReturnReason,
        unused_with_tags: bool,  # noqa: FBT001 - see return_request
        handover: Handover,
        bank_account: str | None = None,
    ) -> Yes | Elicit[Yes]:
        request = return_request(order_id, items, reason, unused_with_tags, handover, bank_account)
        return ask(ctx, lambda: desk.plan_return(request))

    @server.tool(annotations=CHANGES)
    @broken
    @explains
    def start_return(  # noqa: PLR0913, PLR0917 - what the help pages ask for
        ctx: Context,
        order_id: OrderId,
        items: Annotated[list[ReturnItem], Field(min_length=1, max_length=20)],
        reason: ReturnReason,
        unused_with_tags: Annotated[
            bool,
            Field(
                description="True only if the customer said it is unused, with tags and packaging"
            ),
        ],
        handover: Annotated[
            Handover, Field(description="Bring it to a shop (free) or courier pickup ($3)")
        ],
        said: Annotated[Said, Resolve(ask_return)],
        bank_account: Annotated[
            str | None, Field(description="Only for orders paid in cash on delivery")
        ] = None,
    ) -> Answer:
        """Start a return. The customer sees the details and the refund and must confirm. The
        refund is then approved by a person."""
        _agreed(said)
        request = return_request(order_id, items, reason, unused_with_tags, handover, bank_account)
        return desk.start_return(request, key_of(ctx))

    @explains
    def ask_cancel(ctx: Context, order_id: str) -> Yes | Elicit[Yes]:
        return ask(ctx, lambda: desk.plan_cancel(order_id))

    @server.tool(annotations=CHANGES)
    @broken
    @explains
    def cancel_order(
        ctx: Context, order_id: OrderId, said: Annotated[Said, Resolve(ask_cancel)]
    ) -> Answer:
        """Cancel a whole order that has not been sent. The customer must confirm. The refund is
        then approved by a person."""
        _agreed(said)
        return desk.cancel_order(order_id, key_of(ctx))

    @explains
    def ask_discount(
        ctx: Context, order_id: str, kind: DiscountKind, code: str | None = None
    ) -> Yes | Elicit[Yes]:
        return ask(ctx, lambda: desk.plan_discount(order_id, kind, code))

    @server.tool(annotations=CHANGES)
    @broken
    @explains
    def apply_discount(
        ctx: Context,
        order_id: OrderId,
        kind: Annotated[
            DiscountKind, Field(description="pro is for mountain guides and mountain rescue")
        ],
        said: Annotated[Said, Resolve(ask_discount)],
        code: Annotated[
            str | None, Field(description="Only for promo_code, as the customer typed it")
        ] = None,
    ) -> Answer:
        """Apply one discount to an order that is not paid yet. The customer must confirm."""
        _agreed(said)
        return desk.apply_discount(order_id, kind, code, key_of(ctx))

    @server.tool(annotations=CHANGES)
    @broken
    def ask_a_person(
        ctx: Context,
        topic: Topic,
        summary: Annotated[str, Field(description="What the person needs to know", max_length=600)],
    ) -> Answer:
        """Hand over to a person at the shop: warranty claims, damaged, lost or late parcels, price
        match, address changes, complaints, and anything the other tools can't do."""
        return desk.ask_a_person(topic, summary, key_of(ctx))

    return server


def main() -> None:
    settings = ServerSettings()
    if not settings.database.exists():  # started by another MCP client, without our page
        Database(settings.database).fill(load_shop(settings.store_dir))
    elif not Database(settings.database).is_current():
        message = f"{settings.database} is from an older version of the shop: delete it, then start"
        raise SystemExit(message)
    build(settings).run("stdio")


if __name__ == "__main__":
    main()
