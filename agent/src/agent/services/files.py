"""Reads the shop's files (store/) and refuses ones that don't have the shape we expect."""

from dataclasses import dataclass
from pathlib import Path

from pydantic import TypeAdapter

from agent.core.shop import Customer, OrdersFile, Product, PromoCode, Review

_PRODUCTS = TypeAdapter(tuple[Product, ...])
_CUSTOMERS = TypeAdapter(tuple[Customer, ...])
_CODES = TypeAdapter(tuple[PromoCode, ...])
_REVIEWS = TypeAdapter(tuple[Review, ...])


@dataclass(frozen=True, slots=True)
class ShopFiles:
    products: dict[str, Product]
    customers: dict[str, Customer]
    orders: OrdersFile
    codes: dict[str, PromoCode]


def load_shop(store: Path) -> ShopFiles:
    return ShopFiles(
        products={
            p.sku: p for p in _PRODUCTS.validate_json((store / "products.json").read_bytes())
        },
        customers={
            c.id: c for c in _CUSTOMERS.validate_json((store / "customers.json").read_bytes())
        },
        orders=OrdersFile.model_validate_json((store / "orders.json").read_bytes()),
        codes={c.code: c for c in _CODES.validate_json((store / "codes.json").read_bytes())},
    )


def load_reviews(store: Path) -> tuple[Review, ...]:
    return _REVIEWS.validate_json((store / "reviews.json").read_bytes())
