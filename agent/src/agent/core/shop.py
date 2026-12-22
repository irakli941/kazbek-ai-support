"""What the shop's files hold. Money is in whole tetri, 100 to the lari, so nothing is rounded."""

from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict

Lang = Literal["en", "ka"]
Status = Literal["awaiting_payment", "placed", "packed", "sent", "delivered", "cancelled"]
DiscountKind = Literal["promo_code", "student", "pro"]


class _Fact(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")


class Words(_Fact):
    en: str
    ka: str

    def in_(self, lang: Lang) -> str:
        return self.ka if lang == "ka" else self.en


class Product(BaseModel):
    model_config = ConfigDict(frozen=True)

    sku: str
    category: str
    name: Words
    price_gel: int
    weight_g: int
    description: Words


class Address(_Fact):
    city: Words
    street: str


class Customer(_Fact):
    id: str
    name: Words
    email: str
    phone: str
    address: Address
    trail_club: bool
    verified: Literal["student", "pro"] | None
    language: Lang


class Line(_Fact):
    sku: str
    quantity: int
    price_gel: int
    size: str | None = None
    sale: bool = False


class Discount(_Fact):
    kind: DiscountKind
    percent: int
    code: str | None = None


class Delivery(_Fact):
    method: Literal["standard", "same_day", "mountain", "pickup"]
    price_gel: int


class Event(_Fact):
    date: date
    en: str
    ka: str


class Order(_Fact):
    id: str
    customer: str
    status: Status
    placed: date
    payment: Literal["card", "cash_on_delivery", "transfer", "instalments", "gift_card"]
    delivery: Delivery
    lines: tuple[Line, ...]
    discount: Discount | None
    sent: date | None
    expected: date | None
    delivered: date | None
    note: str | None
    tracking: tuple[Event, ...]

    def line(self, sku: str) -> Line | None:
        return next((line for line in self.lines if line.sku == sku), None)

    def unit_paid(self, line: Line) -> int:
        percent = self.discount.percent if self.discount and not line.sale else 0
        return line.price_gel * (100 - percent)

    @property
    def total(self) -> int:
        goods = sum(self.unit_paid(line) * line.quantity for line in self.lines)
        return goods + self.delivery.price_gel * 100

    @property
    def is_paid(self) -> bool:
        if self.payment == "cash_on_delivery":
            return self.status == "delivered"
        return self.status in {"placed", "packed", "sent", "delivered"}


class OrdersFile(_Fact):
    today: date
    orders: tuple[Order, ...]


class PromoCode(_Fact):
    code: str
    percent: int
    until: date
    who: Literal["everyone", "first_order", "staff"]


class Review(_Fact):
    id: str
    sku: str
    stars: int
    lang: Lang
    text: str


def gel(tetri: int, lang: Lang = "en") -> str:
    lari, rest = divmod(tetri, 100)
    amount = f"{lari:,}" + (f".{rest:02}" if rest else "")
    return f"{amount} {'ლარი' if lang == 'ka' else 'GEL'}"
