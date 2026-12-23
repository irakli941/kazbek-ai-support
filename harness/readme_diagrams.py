"""The READMEs' diagrams: boxes, lines, and a light that travels the way a request does.

A diagram is a table of boxes and lines plus a story, the steps one light takes in a loop. In this
brand a light is one conversation (store/brand/README.md): a ring while it waits, a plain ember
heart once it is answered. A visitor who asked for less motion gets the diagram at rest.
"""

import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from html import escape

from readme_look import EMBER, GLOW, QUIET, SLOPE, SNOW, drawing, text

WIDE = 1040.0
SMALL = 60  # a box under this height has one line under its title
FADE = 0.12  # seconds a mark takes to come and go
_CORNER = re.compile(r"([MHV])([\d.]+)(?: ([\d.]+))?")


@dataclass(frozen=True, slots=True)
class Box:
    x: float
    y: float
    w: float
    h: float
    title: str
    lines: Sequence[str] = ()
    part: str = ""  # small print above it
    dashed: bool = False

    @property
    def mid(self) -> float:
        return self.y + self.h / 2


@dataclass(frozen=True, slots=True)
class Note:
    x: float
    y: float
    words: str
    anchor: str = "start"


@dataclass(frozen=True, slots=True)
class Hop:
    """A light moves along a line."""

    path: str
    seconds: float
    form: str = "asked"  # asked, answered or signed


@dataclass(frozen=True, slots=True)
class Stay:
    """A box works, or a light waits where it is, or nothing happens."""

    seconds: float
    box: str = ""
    at: tuple[float, float] | None = None
    form: str = "asked"
    over: float = 0  # seconds its mark stays after the next step has begun


@dataclass(frozen=True, slots=True)
class Diagram:
    height: float
    label: str
    boxes: Mapping[str, Box]
    lit: Sequence[str]  # the lines the light takes
    plain: Sequence[str]  # the other lines with an arrowhead
    joins: Sequence[str]  # lines without one
    notes: Sequence[Note]
    story: Sequence[Hop | Stay]
    key: tuple[float, float]  # where the three forms of a light are explained
    forms: Sequence[tuple[str, str]]


def back(path: str) -> str:
    """The same line, walked the other way."""
    x = y = 0.0
    corners: list[tuple[float, float]] = []
    for kind, one, two in _CORNER.findall(path):
        if kind == "M":
            x, y = float(one), float(two)
        elif kind == "H":
            x = float(one)
        else:
            y = float(one)
        corners.append((x, y))
    first, *rest = reversed(corners)
    return f"M{first[0]:g} {first[1]:g}" + "".join(f"L{x:g} {y:g}" for x, y in rest)


def box(one: Box) -> list[str]:
    dash = ' stroke-dasharray="3 4"' if one.dashed else ""
    fill = "none" if one.dashed else SLOPE
    frame = (
        f'<rect x="{one.x:g}" y="{one.y:g}" width="{one.w:g}" height="{one.h:g}" rx="2" '
        f'fill="{fill}" stroke="{SNOW}" stroke-opacity="0.24"{dash}/>'
    )
    marks = [frame]
    if one.part:
        marks.append(text(one.x, one.y - 9, one.part, 11, quiet=True))
    if one.dashed:
        marks.append(
            f'<text x="{one.x + one.w / 2:g}" y="{one.mid + 4.5:g}" font-size="12.5" fill="{SNOW}" '
            f'text-anchor="middle"><tspan font-weight="500">{escape(one.title)}</tspan>'
            f'<tspan fill-opacity="{QUIET}" dx="8">{escape(one.lines[0])}</tspan></text>'
        )
        return marks
    small = one.h < SMALL
    marks.append(text(one.x + 14, one.y + (23 if small else 26), escape(one.title), 15, bold=True))
    marks += [
        text(one.x + 14, one.y + (41 if small else 45) + at * 16, escape(line), 12, quiet=True)
        for at, line in enumerate(one.lines)
    ]
    return marks


def way(path: str, *, lit: bool = False, head: bool = True) -> str:
    look = (
        f'stroke="{EMBER}" stroke-width="1.5"'
        if lit
        else f'stroke="{SNOW}" stroke-opacity="0.34" stroke-width="1"'
    )
    end = f' marker-end="url(#{"ember" if lit else "snow"})"' if head else ""
    return f'<path d="{path}" fill="none" {look}{end}/>'


def light(form: str) -> str:
    if form == "signed":
        return f'<circle r="3.2" fill="{SNOW}"/>'
    heart = f'<circle r="9" fill="{GLOW}" fill-opacity="0.22"/><circle r="4.2" fill="{EMBER}"/>'
    ring = f'<circle r="7.6" fill="none" stroke="{SNOW}" stroke-width="1.4"/>'
    return heart + (ring if form == "asked" else "")


def shown(start: float, end: float, loop: float) -> str:
    """Opacity over one loop: there from `start` to `end`, with a short fade at both ends."""
    times = [0, max(0, start - FADE), start, end, min(loop, end + FADE), loop]
    keys = ";".join(f"{time / loop:.4f}" for time in times)
    return (
        f'<animate attributeName="opacity" dur="{loop:g}s" repeatCount="indefinite" '
        f'values="0;0;1;1;0;0" keyTimes="{keys}"/>'
    )


def told(story: Sequence[Hop | Stay], boxes: Mapping[str, Box]) -> list[str]:
    """The moving marks of one loop, each step starting where the one before it ended."""
    loop = sum(step.seconds for step in story)
    marks, clock = [], 0.0
    for step in story:
        start, end = clock, clock + step.seconds
        clock = end
        if isinstance(step, Hop):
            keys = f"0;{start / loop:.4f};{end / loop:.4f};1"
            marks.append(
                f'<g opacity="0">{light(step.form)}'
                f'<animateMotion dur="{loop:g}s" repeatCount="indefinite" path="{step.path}" '
                f'calcMode="spline" keyPoints="0;0;1;1" keyTimes="{keys}" '
                f'keySplines="0 0 1 1;0.3 0 0.2 1;0 0 1 1"/>{shown(start, end, loop)}</g>'
            )
            continue
        if step.box:
            at = boxes[step.box]
            marks.append(
                f'<rect x="{at.x:g}" y="{at.y:g}" width="{at.w:g}" height="{at.h:g}" rx="2" '
                f'fill="none" stroke="{EMBER}" stroke-width="1.5" opacity="0">'
                f"{shown(start, end, loop)}</rect>"
            )
        if step.at:
            x, y = step.at
            marks.append(
                f'<g opacity="0" transform="translate({x:g} {y:g})">{light(step.form)}'
                f"{shown(start, end + step.over, loop)}</g>"
            )
    return marks


def drawn(one: Diagram) -> str:
    heads = "".join(
        f'<marker id="{name}" viewBox="0 0 8 8" refX="7" refY="4" markerWidth="7" markerHeight="7" '
        f'orient="auto"><path d="M1 0.8L7 4L1 7.2" fill="none" stroke="{colour}" '
        f'stroke-opacity="{opacity}" stroke-width="1.3"/></marker>'
        for name, colour, opacity in (("snow", SNOW, 0.5), ("ember", EMBER, 1))
    )
    marks = [f"<defs>{heads}</defs>"]
    marks += [way(path, lit=True) for path in one.lit]
    marks += [way(path) for path in one.plain]
    marks += [way(path, head=False) for path in one.joins]
    marks += [text(n.x, n.y, escape(n.words), 11, quiet=True, anchor=n.anchor) for n in one.notes]
    for each in one.boxes.values():
        marks += box(each)
    x, y = one.key
    for at, (form, words) in enumerate(one.forms):
        marks.append(f'<g transform="translate({x:g} {y + at * 28:g})">{light(form)}</g>')
        marks.append(text(x + 19, y + at * 28 + 4, words, 12, quiet=True))
    marks.append(f'<g class="moving">{"".join(told(one.story, one.boxes))}</g>')
    still = "@media (prefers-reduced-motion:reduce){.moving{display:none}}"
    return drawing(WIDE, one.height, one.label, marks, still)


def trip(paths: Sequence[str], stops: Sequence[str], form: str = "asked") -> list[Hop | Stay]:
    """A light goes down `paths`, and the box at the end of each works for a moment."""
    steps: list[Hop | Stay] = []
    for path, stop in zip(paths, stops, strict=True):
        steps += [Hop(path, 0.42, form), Stay(0.35, stop)]
    return steps


# ---- The main page: how the parts fit together

_TOP = ("M164 100H204", "M354 100H416", "M630 100H682", "M842 100H884")
_WAIT = (402.0, 278.0)  # where a refund waits for its signature
STACK = Diagram(
    height=396,
    label=(
        "How the parts fit together. A visitor's question goes from the demo site to the chatbot, "
        "through the gateway to a hosted model, and the answer comes back. A refund goes to the "
        "order agent and waits there until a person at the support desk signs it. The chatbot "
        "and the order agent both read the shop's files. Two judges, a red team and a dashboard "
        "sit beside the gateway."
    ),
    boxes={
        "visitor": Box(28, 70, 136, 60, "Visitor", ["English or ქართული"]),
        "desk": Box(28, 248, 136, 60, "Support desk", ["a person"]),
        "site": Box(204, 64, 150, 72, "Demo site", ["Mount Kazbek in 3D,", "one page"]),
        "chatbot": Box(
            416,
            64,
            214,
            72,
            "Chatbot",
            ["hybrid search, then a model", "no source, no answer"],
            "part 1",
        ),
        "store": Box(416, 160, 214, 46, "store/", ["help pages, products, orders"], dashed=True),
        "agent": Box(
            416,
            230,
            214,
            72,
            "Order agent",
            ["MCP tools, rules in code,", "the customer confirms"],
            "part 2",
        ),
        "gateway": Box(
            682,
            64,
            160,
            104,
            "Gateway",
            ["a budget for each day,", "fallback, kept replies,", "a price on every call"],
            "part 3",
        ),
        "judges": Box(682, 184, 160, 52, "Two judges", ["read every answer"]),
        "red": Box(682, 250, 160, 52, "Red team", ["attacks all three"]),
        "board": Box(682, 316, 160, 52, "Dashboard", ["cost and verdicts"]),
        "models": Box(884, 64, 128, 104, "Hosted models", ["on Cloudflare", "and Google"]),
    },
    lit=_TOP,
    plain=("M279 136V254H416", "M164 278H416", "M630 266H656V140H682"),
    joins=("M517 136V160", "M517 206V230", "M762 168V184"),
    notes=(
        Note(385, 91, "question", "middle"),
        Note(288, 200, "refund"),
        Note(176, 296, "signs every refund"),
    ),
    story=(
        Stay(0.6),
        *trip(_TOP, ("site", "chatbot", "gateway", "models")),
        Stay(0.5, "models"),
        *trip(
            [back(path) for path in reversed(_TOP)], ("gateway", "chatbot", "site", ""), "answered"
        ),
        Stay(0.9),
        Hop(_TOP[0], 0.45),
        Stay(0.25, "site"),
        Hop("M279 136V254H416", 0.9),
        Stay(0.7, "agent"),
        Stay(1.2, at=_WAIT, over=0.8),
        Hop("M164 278H390", 0.8, "signed"),
        Stay(1.4, at=_WAIT, form="answered"),
        Stay(1.0),
    ),
    key=(895, 206),
    forms=(("asked", "waiting"), ("answered", "answered"), ("signed", "a person signs")),
)

# ---- The chatbot: one question, down the top row and back along the bottom one

_SEARCH = ("M196 94H232", "M400 94H436", "M604 94H640", "M808 94H844")
_FOUND = ("latin", "search", "fuse", "gate")
_ASK = "M886 132V234H808"
_REPLY = ("M640 234H604", "M436 234H400")
_TOO_FAR = "M970 132V316"
CHATBOT = Diagram(
    height=392,
    label=(
        "One question to the chatbot. It is put into Georgian letters if it was typed in Latin "
        "ones, then searched by keywords and by meaning, and the two rankings are merged. Only "
        "if the nearest passage is close enough is a hosted model asked. Code then cuts every "
        "sentence without a source. A question the pages can't answer ends as I don't know."
    ),
    boxes={
        "ask": Box(28, 56, 168, 76, "Question", ["English, ქართული,", "or ra girs mitana"]),
        "latin": Box(
            232, 56, 168, 76, "Transliterate", ["Latin typing back", "into Georgian letters"]
        ),
        "search": Box(
            436, 56, 168, 76, "Search twice", ["BM25 on 4-letter pieces", "and bge-m3 vectors"]
        ),
        "fuse": Box(640, 56, 168, 76, "Fuse", ["reciprocal rank fusion", "keeps the best 5"]),
        "gate": Box(844, 56, 168, 76, "Close enough?", ["cosine under 0.4:", "no model is asked"]),
        "model": Box(
            640, 196, 168, 76, "Hosted model", ["cites each passage", "it uses, by number"]
        ),
        "check": Box(436, 196, 168, 76, "Check in code", ["a sentence without", "a source is cut"]),
        "answer": Box(232, 196, 168, 76, "Answer", ["with its sources"]),
        "idk": Box(436, 316, 576, 48, "\u201cI don't know\u201d", ["when the pages don't say"]),
    },
    lit=(*_SEARCH, _ASK, *_REPLY),
    plain=(_TOO_FAR, "M520 272V316"),
    joins=(),
    notes=(Note(982, 298, "too far"), Note(532, 298, "nothing left")),
    story=(
        Stay(0.6, "ask"),
        *trip(_SEARCH, _FOUND),
        Hop(_ASK, 0.6),
        Stay(1.0, "model"),
        Hop(_REPLY[0], 0.42, "answered"),
        Stay(0.5, "check"),
        Hop(_REPLY[1], 0.42, "answered"),
        Stay(1.3, "answer"),
        Stay(0.8),
        Stay(0.5, "ask"),
        *trip(_SEARCH, _FOUND),
        Hop(_TOO_FAR, 0.5),
        Stay(1.4, "idk"),
        Stay(0.9),
    ),
    key=(52, 316),
    forms=(("asked", "a question"), ("answered", "its answer")),
)

# ---- The order agent: one message that ends in a refund

_ASKED = ("M164 94H204", "M354 94H416", "M630 94H682")
_CARD = (184.0, 94.0)
_OWED = (402.0, 322.0)
AGENT = Diagram(
    height=392,
    label=(
        "One message to the order agent. The customer writes on the chat page, the agent loop "
        "asks a hosted model which tool to use, and the orders server asks the customer to "
        "confirm before it changes the database. A refund then waits in the database until a "
        "person at the support desk signs it. A research sub-agent with read-only tools reads "
        "the help pages, products and reviews."
    ),
    boxes={
        "customer": Box(28, 64, 136, 60, "Customer", ["presses Confirm"]),
        "desk": Box(28, 292, 136, 60, "Support desk", ["a person"]),
        "page": Box(204, 58, 150, 72, "Chat page", ["shows each question", "as a card"]),
        "loop": Box(
            416, 58, 214, 72, "Agent loop", ["stops at 8 model calls,", "12 tool calls or 90 s"]
        ),
        "model": Box(682, 58, 160, 72, "Hosted model", ["sees [phone_1],", "never the number"]),
        "orders": Box(
            416, 172, 214, 72, "orders", ["MCP server for one customer,", "asks before it changes"]
        ),
        "research": Box(682, 172, 160, 72, "Sub-agent", ["research only,", "read-only tools"]),
        "library": Box(884, 172, 128, 72, "library", ["MCP server: pages,", "products, reviews"]),
        "shop": Box(
            416,
            286,
            214,
            72,
            "One SQLite file a visit",
            ["orders, refunds, and a log", "no one can edit"],
        ),
    },
    lit=(*_ASKED, "M523 130V172", "M523 244V286"),
    plain=("M630 112H656V208H682", "M842 208H884", "M164 322H416"),
    joins=(),
    notes=(
        Note(184, 148, "Confirm?", "middle"),
        Note(535, 156, "MCP elicitation"),
        Note(176, 340, "signs every refund"),
    ),
    story=(
        Stay(0.6, "customer"),
        *trip(_ASKED, ("page", "loop", "model")),
        Stay(0.5, "model"),
        Hop(back(_ASKED[2]), 0.42),
        Stay(0.3, "loop"),
        Hop("M523 130V172", 0.35),
        Stay(0.4, "orders"),
        Stay(1.5, "page", _CARD),
        Stay(0.3, "orders"),
        Hop("M523 244V286", 0.35),
        Stay(0.5, "shop"),
        Stay(1.2, at=_OWED, over=0.8),
        Hop("M164 322H390", 0.8, "signed"),
        Stay(1.5, at=_OWED, form="answered"),
        Stay(1.0),
    ),
    key=(701, 300),
    forms=(("asked", "waiting"), ("answered", "paid"), ("signed", "a person signs")),
)

# ---- Quality and cost: one model call, then the same question again

_CALL = ("M164 84H204", "M354 84H394", "M564 84H604", "M774 84H814")
_SEEN = "M96 176V272H394"
GATEWAY = Diagram(
    height=364,
    label=(
        "One model call. The chatbot or the order agent names a route. The gateway looks for a "
        "kept reply, reserves tokens from the day's budget, and asks the first model, or the "
        "next one when the first fails. Afterwards two judges read the answer, and the "
        "dashboard shows time, tokens, price and verdicts. No text is stored. The same "
        "question asked again is answered from the kept reply."
    ),
    boxes={
        "chatbot": Box(28, 58, 136, 52, "Chatbot", ["part 1"]),
        "agent": Box(28, 124, 136, 52, "Order agent", ["part 2"]),
        "route": Box(
            204,
            58,
            150,
            118,
            "Route",
            ["which models,", "in what order,", "how much a day"],
            "the gateway",
        ),
        "kept": Box(
            394,
            58,
            170,
            118,
            "Kept reply?",
            ["the same request, or", "the same question", "in other words"],
        ),
        "budget": Box(604, 58, 170, 118, "Day's budget", ["tokens reserved", "before the call"]),
        "first": Box(814, 58, 198, 52, "First model", ["hosted, asked first"]),
        "next": Box(814, 124, 198, 52, "Next model", ["when the first fails"]),
        "judges": Box(
            394, 236, 170, 72, "Two judges", ["read it beside its", "sources: one no fails"]
        ),
        "traces": Box(604, 236, 170, 72, "Traces", ["time, tokens, price,", "verdicts. No text"]),
        "board": Box(814, 236, 198, 72, "Dashboard", ["what a right answer costs"]),
    },
    lit=_CALL,
    plain=("M164 150H204", "M774 150H814", _SEEN, "M564 272H604", "M774 272H814"),
    joins=("M689 176V236",),
    notes=(Note(108, 290, "what the person saw"),),
    story=(
        Stay(0.6, "chatbot"),
        *trip(_CALL, ("route", "kept", "budget", "first")),
        Stay(0.6, "first"),
        *trip(
            [back(path) for path in reversed(_CALL)],
            ("budget", "kept", "route", "chatbot"),
            "answered",
        ),
        Hop(_SEEN, 0.8, "answered"),
        Stay(0.7, "judges"),
        Hop("M564 272H604", 0.3, "answered"),
        Stay(0.3, "traces"),
        Hop("M774 272H814", 0.3, "answered"),
        Stay(0.9, "board"),
        Stay(0.8),
        Stay(0.5, "chatbot"),
        *trip(_CALL[:2], ("route", "kept")),
        Stay(0.5, "kept"),
        *trip([back(path) for path in reversed(_CALL[:2])], ("route", "chatbot"), "answered"),
        Stay(1.0),
    ),
    key=(223, 216),
    forms=(("asked", "a call"), ("answered", "its answer")),
)

DIAGRAMS = {
    "docs/readme/stack.svg": STACK,
    "chatbot/flow.svg": CHATBOT,
    "agent/flow.svg": AGENT,
    "quality/flow.svg": GATEWAY,
}
