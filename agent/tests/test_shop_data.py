"""The invented orders are real enough: they point at real things and keep the shop's own rules."""

from agent.core.shop import Order
from agent.services.files import ShopFiles

FREE_FROM = 250


def delivery_price(order: Order, city: str) -> int:
    goods = sum(line.price_gel * line.quantity for line in order.lines)
    match order.delivery.method:
        case "standard":
            normal = 8 if city == "Tbilisi" else 12
            return 0 if goods >= FREE_FROM else normal
        case "mountain":
            return 20
        case "same_day":
            return 15
        case "pickup":
            return 0


def test_orders_point_at_real_customers_and_products(shop: ShopFiles) -> None:
    for order in shop.orders.orders:
        assert order.customer in shop.customers
        for line in order.lines:
            price = shop.products[line.sku].price_gel
            assert line.price_gel < price if line.sale else line.price_gel == price


def test_delivery_prices_follow_the_help_pages(shop: ShopFiles) -> None:
    for order in shop.orders.orders:
        city = shop.customers[order.customer].address.city.en
        assert order.delivery.price_gel == delivery_price(order, city), order.id


def test_dates_are_in_order_and_not_in_the_future(shop: ShopFiles) -> None:
    for order in shop.orders.orders:
        days = [day for day in (order.placed, order.sent, order.delivered) if day]
        assert days == sorted(days)
        assert days[-1] <= shop.orders.today
        assert (order.delivered is not None) == (order.status == "delivered")


def test_cash_on_delivery_keeps_its_limits(shop: ShopFiles) -> None:
    for order in shop.orders.orders:
        if order.payment == "cash_on_delivery":
            assert shop.customers[order.customer].address.city.en == "Tbilisi"
            assert order.total <= 500_00
