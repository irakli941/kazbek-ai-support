"""What the program itself says to the customer, never written by a model."""

import re

from agent.core.shop import Lang, dollars

_CODE = re.compile(r"\S*[\d@]\S*")  # NO-1004, FOG10, an email: the same in every language


def language_of(text: str, otherwise: Lang) -> Lang:
    letters = [letter for letter in _CODE.sub("", text) if letter.isalpha()]
    if not letters:
        return otherwise
    georgian = sum("ა" <= letter <= "ჿ" for letter in letters)
    return "ka" if georgian * 2 > len(letters) else "en"


def over_limit(lang: Lang) -> str:
    if lang == "ka":
        return (
            "ამას თავად ვერ ვასრულებ, ამიტომ თქვენი შეკითხვა ჩვენს თანამშრომელს გადავეცი. "
            "ერთ სამუშაო დღეში გიპასუხებთ."
        )
    return (
        "I can't finish this myself, so I passed it to a person at the shop. "
        "They answer within one working day."
    )


def no_person(lang: Lang) -> str:
    if lang == "ka":
        return (
            "ამას თავად ვერ ვასრულებ და თანამშრომელსაც ვერ გადავეცი. "
            "გთხოვთ, რამდენიმე წუთში ისევ მოგვწერეთ."
        )
    return (
        "I can't finish this myself, and I couldn't pass it to a person either. "
        "Please write again in a few minutes."
    )


def refund_decided(amount: int, note: str, lang: Lang, *, paid: bool) -> str:
    money = dollars(amount)
    if lang == "ka":
        yes = f"ჩვენმა თანამშრომელმა თქვენი თანხის, {money}, დაბრუნება დაადასტურა."
        no = f"ჩვენმა თანამშრომელმა თანხის, {money}, დაბრუნება არ დაადასტურა."
    else:
        yes = f"A person at the shop approved your refund of {money}."
        no = f"A person at the shop did not approve the refund of {money}."
    return f"{yes if paid else no} {note}".strip()
