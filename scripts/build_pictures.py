#!/usr/bin/env python3
"""Draw the two animated pictures of the README, each as dark, light and phone files.

    python scripts/build_pictures.py

Tool names, model ids, flags and prices are read from src/, so the script stops when one of
them no longer fits the picture. The terminal lines are what Claude Code 2.1.358 printed on
2026-12-31 (its check mark stands at the end of the line). The two answers have the form that
bedrock_compare prints, with the tokens and times of recorded calls in
docs/benchmark/results.json; their text was not recorded, so it is drawn as plain bars.
"""

from __future__ import annotations

import html
import json
import re
from dataclasses import dataclass, field
from itertools import pairwise
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "readme"

THEMES = {
    "dark": {
        "canvas": "#0b1012",
        "paper": "#12191d",
        "edge": "rgba(255,255,255,.13)",
        "bar": "rgba(255,255,255,.15)",
        "text": "#eef2f5",
        "dim": "#9ba8b2",
        "accent": "#60a5fa",
        "tint": "rgba(96,165,250,.14)",
        "done": "#4ade80",
        "bad": "#f87171",
    },
    "light": {
        "canvas": "#f4f6f8",
        "paper": "#ffffff",
        "edge": "rgba(11,16,18,.16)",
        "bar": "rgba(11,16,18,.13)",
        "text": "#10181d",
        "dim": "#56636d",
        "accent": "#2563eb",
        "tint": "rgba(37,99,235,.09)",
        "done": "#15803d",
        "bad": "#b91c1c",
    },
}

SANS = (
    "-apple-system,BlinkMacSystemFont,'Segoe UI','Noto Sans',Helvetica,Arial,sans-serif"
)
MONO = (
    "ui-monospace,SFMono-Regular,'SF Mono',Menlo,Consolas,'Liberation Mono',monospace"
)

Box = tuple[float, float, float, float]


# ------------------------------------------------------------------------ one picture


def num(value: float) -> str:
    return f"{value:.4f}".rstrip("0").rstrip(".")


def wrap(text: str, width: int) -> list[str]:
    lines = [""]
    for word in text.split():
        if lines[-1] and len(lines[-1]) + 1 + len(word) > width:
            lines.append("")
        lines[-1] = f"{lines[-1]} {word}".strip()
    return lines


def say(x: float, y: float, text: str, kind: str = "", anchor: str = "") -> str:
    """One text. kind: m mono, b bold, d dim, a accent, and the size classes of write()."""
    label = f' class="{kind}"' if kind else ""
    place = f' text-anchor="{anchor}"' if anchor else ""
    return f'<text{label} x="{num(x)}" y="{num(y)}"{place}>{html.escape(text)}</text>'


def pair(
    x: float, y: float, kind: str, first: str, second: str, kinds: tuple[str, str]
) -> str:
    """Two texts in one line, the second right behind the first in every font."""
    return (
        f'<text class="{kind}" x="{num(x)}" y="{num(y)}">'
        f'<tspan class="{kinds[0]}">{html.escape(first)}</tspan>'
        f'<tspan class="{kinds[1]}" dx="7">{html.escape(second)}</tspan></text>'
    )


class Picture:
    """Opens on its finished state, clears it, and builds it again on one clock."""

    def __init__(
        self, ident: str, theme: str, phone: bool, clock: float, clear: float
    ) -> None:
        self.ident = ident
        self.color = THEMES[theme]
        self.phone = phone
        self.file = f"-{theme}{'-phone' if phone else ''}"
        self.width = 340 if phone else 880
        self.clock = clock
        self.clear = clear
        self.parts: list[str] = []

    def add(self, *parts: str) -> None:
        self.parts.extend(parts)

    def track(self, name: str, points: list[tuple], jump: bool = False) -> str:
        """One attribute over the whole loop. It holds a value or eases to the next one."""
        points = [*points, (self.clock, points[-1][1])]
        times = ";".join(num(at / self.clock) for at, _ in points)
        values = ";".join(
            " ".join(map(num, value)) if isinstance(value, tuple) else num(value)
            for _, value in points
        )
        mode = 'calcMode="discrete"'
        if not jump:
            eases = [
                "0 0 1 1" if a[1] == b[1] else ".3 .7 .2 1" for a, b in pairwise(points)
            ]
            mode = f'calcMode="spline" keySplines="{";".join(eases)}"'
        return (
            f'<animate attributeName="{name}" dur="{num(self.clock)}s" '
            f'repeatCount="indefinite" keyTimes="{times}" values="{values}" {mode}/>'
        )

    def enter(
        self, at: float, content: str, back: tuple[float, float] | None = None
    ) -> str:
        """There at rest, gone at the clear, in again at its beat. `back` dims it."""
        points = [
            (0, 1),
            (self.clear, 1),
            (self.clear + 0.3, 0),
            (at, 0),
            (at + 0.3, 1),
        ]
        if back:
            start, end = back
            points += [(start, 1), (start + 0.3, 0.4), (end, 0.4), (end + 0.3, 1)]
        return f'<g opacity="1">{self.track("opacity", points)}{content}</g>'

    def carry(
        self, leave: float, start: Box, place: Box, content: str, late: float = 0
    ) -> str:
        """Like enter, but it travels with the frame from one box to its own place."""
        gone, way = self.clear + 0.3, (start[0] - place[0], start[1] - place[1])
        shown = [
            (0, 1),
            (self.clear, 1),
            (gone, 0),
            (leave + late, 0),
            (leave + 0.3 + late, 1),
        ]
        moves = [(0, (0, 0)), (gone, (0, 0)), (gone + 0.01, way), (leave, way)]
        moves.append((leave + 0.6, (0, 0)))
        slide = self.track("transform", moves).replace(
            "<animate ", '<animateTransform type="translate" ', 1
        )
        return f'<g opacity="1">{self.track("opacity", shown)}{slide}{content}</g>'

    def typed(
        self, name: str, box: Box, beat: Box, count: int, content: str, stays: bool
    ) -> str:
        """Uncovers a line character by character. beat: start, end, gone, back."""
        x, y, width, height = box
        start, end, gone, back = beat
        steps = [
            (start + (end - start) * i / count, width * i / count)
            for i in range(1, count + 1)
        ]
        clip = [(0, width), (back, 0), *steps] if stays else [(0, 0), *steps, (gone, 0)]
        shown = [(0, 1), (gone, 1), (gone + 0.3, 0), (back, 0), (back + 0.02, 1)]
        fade = self.track("opacity", shown) if stays else ""
        ident = f"{self.ident}-{name}"
        return (
            f'<clipPath id="{ident}"><rect x="{num(x)}" y="{num(y)}" '
            f'width="{num(clip[0][1])}" height="{num(height)}">'
            f"{self.track('width', clip, jump=True)}</rect></clipPath>"
            f'<g clip-path="url(#{ident})"><g opacity="1">{fade}{content}</g></g>'
        )

    def frame(self, stops: list[tuple[float, Box]]) -> str:
        """The one blue frame: it fades in at the first stop and moves to the others."""
        rest, gone = stops[-1][1], self.clear + 0.3
        shown = stops[0][0]
        moves = self.track(
            "opacity",
            [(0, 1), (self.clear, 1), (gone, 0), (shown - 0.3, 0), (shown, 1)],
        )
        for i, name in enumerate(("x", "y", "width", "height")):
            points = [(0, rest[i]), (gone, rest[i]), (gone + 0.01, stops[0][1][i])]
            for (_, before), (at, box) in pairwise(stops):
                points += [(at - 0.6, before[i]), (at, box[i])]
            if len({value for _, value in points}) > 1:
                moves += self.track(name, points)
        return self.box(
            rest, 6, "tint", f'{self.color["accent"]}" stroke-width="1.5', moves
        )

    def box(
        self, box: Box, radius: float, fill: str, stroke: str = "", inside: str = ""
    ) -> str:
        x, y, width, height = map(num, box)
        return (
            f'<rect x="{x}" y="{y}" width="{width}" height="{height}" '
            f'rx="{num(radius)}" fill="{self.color[fill]}" '
            f'stroke="{stroke or self.color["edge"]}"'
            f"{f'>{inside}</rect>' if inside else '/>'}"
        )

    def line(
        self, path: str, color: str = "edge", width: float = 1, fill: str = "none"
    ) -> str:
        return (
            f'<path d="{path}" fill="{self.color.get(fill, fill)}" '
            f'stroke="{self.color[color]}" stroke-width="{width}" '
            'stroke-linecap="round" stroke-linejoin="round"/>'
        )

    def check(self, x: float, y: float) -> str:
        return self.line(f"M{num(x)} {num(y)}l3.6 3.8 7-8", "done", 2.2)

    def cross(self, x: float, y: float) -> str:
        return self.line(f"M{num(x + 1)} {num(y - 4)}l8 8m0-8l-8 8", "bad", 2.2)

    def sheet(self, box: Box) -> str:
        """A page with its corner turned down."""
        x, y, width, height = box
        edge = (
            f"M{num(x)} {num(y)}h{num(width - 14)}l14 14v{num(height - 14)}"
            f"h-{num(width)}z"
        )
        fold = f"M{num(x + width - 14)} {num(y)}v14h14"
        return self.line(edge, fill="paper") + self.line(fold)

    def bars(self, x: float, y: float, *widths: float, gap: float = 9) -> str:
        """Lines of text too small to read."""
        return "".join(
            f'<rect x="{num(x)}" y="{num(y + i * gap)}" width="{num(width)}" '
            f'height="3" rx="1.5" fill="{self.color["bar"]}"/>'
            for i, width in enumerate(widths)
        )

    def panel(self, box: Box, head: float, pad: float, title: str, where: str) -> str:
        """A paper card with a title on the left and its place on the right."""
        x, y, width, _ = box
        low = y + head / 2 + 5
        return (
            self.box(box, 10, "paper")
            + self.line(f"M{num(x)} {num(y + head + 0.5)}h{num(width)}")
            + say(x + pad, low, title, "t b")
            + say(x + width - pad, low, where, "s d", "end")
        )

    def write(
        self, name: str, height: float, title: str, about: str, sizes: dict
    ) -> None:
        """sizes: class name to font size in px. about: the whole story in words."""
        width, color, ident = self.width, self.color, self.ident
        size = "".join(f".{key}{{font-size:{value}px}}" for key, value in sizes.items())
        body = "\n".join(self.parts)
        text = (
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" '
            f'height="{num(height)}" viewBox="0 0 {width} {num(height)}" role="img" '
            f'aria-labelledby="{ident}-t {ident}-d">\n'
            f'<title id="{ident}-t">{html.escape(title)}</title>\n'
            f'<desc id="{ident}-d">{html.escape(about)}</desc>\n'
            f"<style>text{{font-family:{SANS};fill:{color['text']}}}"
            f".m{{font-family:{MONO}}}.d{{fill:{color['dim']}}}"
            f".a{{fill:{color['accent']}}}.b{{font-weight:600}}{size}</style>\n"
            f"{self.box((0.5, 0.5, width - 1, height - 1), 14, 'canvas')}\n"
            f"{body}\n</svg>\n"
        )
        OUT.mkdir(parents=True, exist_ok=True)
        path = OUT / f"{name}{self.file}.svg"
        path.write_bytes(text.encode("utf-8"))
        print(f"{path.name}: {len(text.encode('utf-8')) / 1024:.1f} KB")


# ---------------------------------------------------------------------------- install


@dataclass
class Install:
    """Left: what is typed, what it prints, what is there now. Right: one ask."""

    lines: list[tuple[str, str]]  # ("run", command), ("ok", output), ("out", output)
    lands: str  # what the list below the output is
    items: list[tuple[str, str]]  # name, a few words
    pick: int  # the item that the ask uses
    request: str
    chip: str  # what happens to the picked item: "skill loaded", "tool called"
    answer: list[tuple[str, str]]  # kind, text. kinds: "", b, d, m, ok, bad, gap, code
    prompt: str = "$"
    title: str = "Install once"
    where: str = "your terminal"
    then: str = "Then just ask"
    agent: str = "your agent"
    about: str = field(default="", kw_only=True)


def install(data: Install, theme: str, phone: bool, name: str = "install") -> None:
    if phone:
        x, y, width, ax, awidth, pad = 10, 10, 320, 10, 320, 14
        head, mono, small, row, field_h, space, line = 36, 11, 11, 20, 32, 12, 18
        sizes = {"t": 14, "s": 11, "c": 11, "n": 11, "r": 12.5, "k": 11}
    else:
        x, y, width, ax, awidth, pad = 20, 20, 412, 446, 414, 16
        head, mono, small, row, field_h, space, line = 40, 13, 12, 23, 34, 16, 21
        sizes = {"t": 15, "s": 12.5, "c": 13, "n": 12, "r": 13.5, "k": 12.5}
    char = 0.6 * mono
    columns = int((width - 2 * pad - 2 * char) / char)

    # The beats: every line of the terminal, the list, the ask, the answer.
    rows, at = [], 1.4
    for kind, text in data.lines:
        parts = wrap(text, columns)
        if kind == "run":
            took = min(max(len(text) / 30, 0.8), 2.2)
            rows.append((kind, parts, at, at + took))
            at += took + 0.35
        else:
            rows.append((kind, parts, at, at))
            at += 0.35
    listed, picked = at + 0.1, at + 1.2
    ask = picked + 0.4
    sent = ask + min(max(len(data.request) / 26, 0.8), 1.6) + 0.2
    chosen, answered = sent + 0.9, sent + 1.3
    pic = Picture(name[:2], theme, phone, round(answered + 4, 1), 0.9)

    # The terminal.
    ink, low = x + pad, y + head + (24 if phone else 29)
    under, last = [], (0.0, 0.0, 0.0, 0.0)
    for i, (kind, parts, start, end) in enumerate(rows):
        if kind == "run":
            if i:
                low += 6
            under.append(say(ink, low, data.prompt, "m c a"))
            total = sum(map(len, parts))
            for j, part in enumerate(parts):
                took = (end - start) * len(part) / total
                under.append(
                    pic.typed(
                        f"c{i}{j}",
                        (ink + 2 * char - 1, low - mono - 2, len(part) * char + 14, 20),
                        (start, start + took, 0.9, 1.25),
                        len(part),
                        say(ink + 2 * char, low, part, "m c b"),
                        stays=True,
                    )
                )
                start += took
                low += row
        else:
            mark = pic.check(ink, low - 0.34 * mono) if kind == "ok" else ""
            texts = "".join(
                say(ink + 2 * char + 3, low + j * (row - 3), part, "m c d")
                for j, part in enumerate(parts)
            )
            under.append(pic.enter(start, mark + texts))
            last = (
                ink - 6,
                low - mono - 3,
                width - 2 * pad + 12,
                (row - 3) * len(parts) + 5,
            )
            low += (row - 3) * len(parts) + 4
    top = low - 4

    # The answer.
    ay = 0.0 if phone else y
    left, right = ax + pad - 2, ax + awidth - pad + 2
    wide = min(len(data.request) * (6.3 if phone else 6.9) + 28, right - left)
    pitch = 24 if phone else 27
    list_h = 30 + pitch * len(data.items)
    steps = {"gap": 8, "code": line + 8}
    note_h = sum(steps.get(kind, line) for kind, _ in data.answer) + 18
    end = top + list_h + 12
    if phone:
        ay = end + 10
    bubble: Box = (right - wide, ay + head + space, wide, field_h)
    chip: Box = (left, bubble[1] + field_h + space, 0, field_h - 5)
    note_y = chip[1] + chip[3] + space
    done = note_y + note_h + space + field_h + 12
    if not phone:
        end = done = max(end, done)
    field_y = done - 12 - field_h
    note_h = field_y - space - note_y
    list_h = end - 12 - top
    pitch = min((list_h - 34) / len(data.items), pitch + 8)

    pic.add(
        pic.panel((x, y, width, end - y), head, pad, data.title, data.where),
        pic.panel((ax, ay, awidth, done - ay), head, pad, data.then, data.agent),
    )
    shelf: Box = (ink - 6, top, width - 2 * pad + 12, list_h)
    names = max(len(item) for item, _ in data.items) * 0.6 * small + 14
    spots = [
        (ink - 1, top + 27 + pitch * i, width - 2 * pad + 2, pitch - 2)
        for i in range(len(data.items))
    ]
    chip_w = (len(data.items[data.pick][0]) * 0.6 + len(data.chip) * 0.52) * small + 48
    chip = (*chip[:2], min(chip_w, right - left), chip[3])
    stops = [(rows[-1][3] + 0.3, last), (picked, spots[data.pick]), (chosen, chip)]
    cards = pic.box(shelf, 8, "canvas") + say(ink + 6, top + 18, data.lands, "s d")
    words = "".join(
        say(ink + 8, spot[1] + pitch / 2 + 3, item, "m n b")
        + say(ink + 8 + names, spot[1] + pitch / 2 + 3, text, "s d")
        for spot, (item, text) in zip(spots, data.items)
    )
    pic.add(pic.enter(listed, cards), pic.frame(stops), *under)
    pic.add(pic.enter(listed, words))

    base = field_y + field_h / 2 + 4.6
    hint = [(0, 1), (ask - 0.02, 1), (ask, 0), (sent, 0), (sent + 0.3, 1)]
    icon_x, icon_y = chip[0] + 11, chip[1] + chip[3] / 2
    icon = f"M{num(icon_x)} {num(icon_y - 6.5)}h6l4 4v9h-10zm6 0v4h4"
    pic.add(
        pic.box((left, field_y, right - left, field_h), field_h / 2, "canvas"),
        f'<g opacity="1">{pic.track("opacity", hint)}'
        f"{say(left + 16, base, 'Ask for anything', 'r d')}</g>",
        pic.typed(
            "ask",
            (left + 12, field_y + 2, right - left - 24, field_h - 4),
            (ask, sent - 0.2, sent, 0),
            len(data.request),
            say(left + 16, base, data.request, "r"),
            stays=False,
        ),
        pic.enter(
            sent,
            pic.box(bubble, 12, "canvas")
            + say(
                bubble[0] + bubble[2] / 2,
                bubble[1] + field_h / 2 + 4.6,
                data.request,
                "r",
                "middle",
            ),
        ),
        pic.carry(
            chosen - 0.6,
            (ink + 8, spots[data.pick][1] + pitch / 2 + 3, 0, 0),
            (icon_x + 18, icon_y + 4.4, 0, 0),
            pic.line(icon, "accent", 1.3)
            + pair(
                icon_x + 18,
                icon_y + 4.4,
                "k",
                data.items[data.pick][0],
                data.chip,
                ("m b", "d"),
            ),
        ),
    )
    reply, low = pic.box((left, note_y, right - left, note_h), 8, "canvas"), note_y + 24
    for kind, text in data.answer:
        if kind == "gap":
            low += 8
            continue
        if kind == "code":  # the reply itself, too small to read: widths of its lines
            first, *rest = map(int, text.split())
            reply += pic.bars(left + 13, low - 8, first)
            reply += pic.bars(left + 27, low + 1, *rest)
            low += line + 8
            continue
        mark = {"ok": pic.check, "bad": pic.cross}.get(kind)
        if mark:
            reply += mark(left + 13, low - 4)
        look = {"b": "k b", "d": "k d", "m": "m n"}.get(kind, "k")
        reply += say(left + (31 if mark else 13), low, text, look)
        low += line
    pic.add(pic.enter(answered, reply))
    pic.write(
        name, done + (10 if phone else 20), f"{data.title}, then ask", data.about, sizes
    )


def draw(*pictures) -> None:
    """Every picture as dark, light, dark for phones and light for phones."""
    for theme in THEMES:
        for phone in (False, True):
            for picture in pictures:
                picture(theme, phone)


# ------------------------------------------------------------------------ this repo


def read(path: str) -> str:
    return (ROOT / path).read_text(encoding="utf-8")


def must(path: str, *words: str) -> None:
    text = read(path)
    for word in words:
        assert word in text, f"{path} no longer says {word!r}"


PACKAGE = json.loads(read("package.json"))["name"]
TOOLS = re.findall(r'registerTool\(\s*"(\w+)"', read("src/index.ts"))
MODELS = json.loads(read("src/data/text-models.json"))
BY_ALIAS = {alias: model for model in MODELS for alias in model["aliases"]}
BENCH = json.loads(read("docs/benchmark/results.json"))


def money(usd: float) -> str:
    """The same rounding as formatCost in src/cost.ts, for amounts under a cent."""
    assert usd < 0.01
    return "<$0.0001" if usd < 0.0001 else f"~${usd:.4f}"


def recorded(alias: str) -> tuple[list[tuple[str, str]], float]:
    """One section of a bedrock_compare reply, from the first recorded call for the code prompt."""
    model = BY_ALIAS[alias]
    call = next(
        call
        for call in BENCH["calls"]
        if (call["modelId"], call["prompt"], call["run"]) == (model["id"], "code", 1)
    )
    tokens = call["inputTokens"], call["outputTokens"]
    price = model["price"]
    usd = (tokens[0] * price["input"] + tokens[1] * price["output"]) / 1e6
    stats = (
        f"Tokens: {tokens[0]} in / {tokens[1]} out | {money(usd)} | "
        f"Latency: {call['latencyMs'] / 1000:.1f}s"
    )
    return [("b", f"{model['name']} ({model['provider']})"), ("d", stats)], usd


must(
    "src/index.ts",
    "`## ${label}\\n`",
    "`*Tokens: ${r.inputTokens} in / ${r.outputTokens} out | `",
    "Latency: ${(r.latencyMs / 1000).toFixed(1)}s",
    "*Est. cost: ${total} total*",
)
assert any("is_palindrome(s)" in prompt["text"] for prompt in BENCH["prompts"])
QWEN, QWEN_USD = recorded("qwen-coder")
NOVA, NOVA_USD = recorded("nova-pro")
SHOWN = [
    ("bedrock_ask", "one model answers"),
    ("bedrock_compare", "2 to 5 models side by side"),
    ("bedrock_judge", "a judge picks the best"),
    ("bedrock_panel", "they discuss it in turn"),
]
assert {name for name, _ in SHOWN} < set(TOOLS)

INSTALL = Install(
    lines=[
        ("run", f"claude mcp add --scope user bedrock -- npx -y {PACKAGE}"),
        (
            "out",
            f"Added stdio MCP server bedrock with command: npx -y {PACKAGE} to user config",
        ),
        ("run", "claude mcp list"),
        ("ok", f"bedrock: npx -y {PACKAGE} - Connected"),
    ],
    lands=f"{len(TOOLS)} tools, on your own AWS account",
    items=[*SHOWN, (f"{len(TOOLS) - len(SHOWN)} more", "images, video, embeddings")],
    pick=1,
    title="Add it once",
    request="ask qwen and nova for is_palindrome(s)",
    chip="tool called",
    answer=[
        *QWEN,
        ("code", "128 176 150"),
        ("gap", ""),
        *NOVA,
        ("code", "128 206 164"),
        ("gap", ""),
        ("d", f"Est. cost: {money(QWEN_USD + NOVA_USD)} total"),
    ],
    about=f"In a terminal, claude mcp add adds the server bedrock, which runs npx -y {PACKAGE}, "
    f"and claude mcp list shows it as connected. The agent now has {len(TOOLS)} tools: "
    f"{', '.join(TOOLS)}. Someone asks for is_palindrome(s) from Qwen and Nova. "
    "bedrock_compare is called and returns both answers, each with its tokens, estimated cost "
    f"and latency: {QWEN[0][1]}, {QWEN[1][1]}; {NOVA[0][1]}, {NOVA[1][1]}.",
)

# The counts in the README are checked here too.
EDITS, IMAGES, VIDEOS, EMBEDDINGS = (
    len(json.loads(read(f"src/data/{kind}-models.json")))
    for kind in ("image-edit", "image", "video", "embedding")
)
README = " ".join(read("README.md").split())
for count in (
    f"{len(MODELS)} text models from {len({model['provider'] for model in MODELS})} providers",
    f"{IMAGES} image models, {EDITS} image-editing services, {VIDEOS} video model",
    f"{EMBEDDINGS} embedding models",
    f"{len(TOOLS)} tools",
):
    assert count in README, f"README.md no longer says {count!r}"
assert all(f"| `{tool}` |" in README for tool in TOOLS), (
    "a tool is missing in README.md"
)

# Four families that need four different requests. What is kept and what is dropped comes from
# the flags in the registry, by the rules of buildConverseInput and effortFor.
LANES = ["claude-opus", "kimi-k3.1", "nova-pro", "gemma"]
BUSY = LANES.index("kimi-k3.1")
ERROR = "Too many tokens"


def settings(alias: str) -> list[tuple[str, bool]]:
    model = BY_ALIAS[alias]
    effort = "reasoning_effort" if model.get("api") == "mantle" else "effort"
    return [
        ("temperature 0.2", not model.get("noTemperature")),
        (f"{effort} high", bool(model.get("effort"))),
    ]


assert len({tuple(kept for _, kept in settings(alias)) for alias in LANES}) == 4, (
    "the four models no longer need four different requests"
)
assert [BY_ALIAS[alias].get("api") for alias in LANES] == [None, None, None, "mantle"]
must("src/index.ts", "Promise.allSettled(", "**Error:** ${errMsg}")
must("src/bedrock/converse.ts", "if (!info?.noTemperature)", "info.effort ? effort")
must("src/bedrock/mantle.ts", "reasoning_effort", "chat/completions")
must("src/judge.ts", "Score each answer from 1 to 10", 'DEFAULT_JUDGE = "claude-opus"')
must("CHANGELOG.md", f'("{ERROR}")', "every live call on 2026-12-22 was rate-limited")


def setting(
    pic: Picture, x: float, y: float, text: str, kept: bool, at: float, cut: float
) -> str:
    """A setting of the call. One that the model refuses is struck out at `cut`."""
    if kept:
        return pic.enter(at, say(x, y, text, "m n"))
    asked = [(0, 0), (at, 0), (at + 0.3, 1), (cut, 1), (cut + 0.3, 0)]
    gone = say(x, y, text, "m n d").replace(
        "<text ", '<text text-decoration="line-through" ', 1
    )
    return (
        f'<g opacity="0">{pic.track("opacity", asked)}{say(x, y, text, "m n")}</g>'
        + pic.enter(cut, gone)
    )


def rail(pic: Picture, x: float, y: float, width: float, at: float) -> str:
    """A way that is walked: it grows to its end and stays."""
    grow = [(0, width), (pic.clear, width), (pic.clear + 0.3, 0)]
    grow += [(at, 0), (at + 0.6, width)]
    return (
        f'<rect x="{num(x)}" y="{num(y)}" width="{num(width)}" height="1.6" rx=".8" '
        f'fill="{pic.color["dim"]}">{pic.track("width", grow)}</rect>'
    )


def key(pic: Picture, x: float, y: float) -> str:
    """A small key, its ring on the left."""
    ring = f"M{num(x)} {num(y)}a4 4 0 1 0 8 0a4 4 0 1 0-8 0"
    return pic.line(f"{ring}M{num(x + 8)} {num(y)}h11v4m-4-4v3", "accent", 1.6)


def how_it_works(theme: str, phone: bool) -> None:
    """One call, four requests with one key, the answers side by side, and who decides."""
    pic = Picture("how", theme, phone, clock=14.5, clear=0.9)
    called, named, fitted, sent, back, chosen = 1.5, 2.3, 3.8, 5.7, 7.3, 9.6
    names = [BY_ALIAS[alias]["name"] for alias in LANES]
    if phone:
        x, width, top, row, small = 10, 320, 108, 84, 6.6
        sizes = {"t": 13, "s": 11, "c": 11, "n": 11, "k": 11.5}
        call = (x, 10.0, width, 86.0)
        head = 34
    else:
        x, width, top, row, small = 20, 840, 92, 54, 7.2
        sizes = {"t": 14, "s": 12.5, "c": 13, "n": 12, "k": 12.5}
        call = (x, 20.0, width, 50.0)
        head = 38
    lanes = (x, top, width, head + row * len(LANES) + 8)
    rows = [top + head + 2 + row * i for i in range(len(LANES))]
    low = lanes[1] + lanes[3] + (12 if phone else 24)

    # The call: the names in it travel to their rows.
    pic.add(pic.box(call, 10, "paper"), pic.box(lanes, 10, "paper"))
    if phone:
        spots = [(x + 14, 53), (x + 14 + 13 * small, 53)]
        spots += [(x + 14, 70), (x + 14 + 13 * small, 70)]
        cards = [(x, low, width, 88), (x, low + 100, width, 88)]
        areas = [
            (x + 4, 14, width - 8, 78),
            (x + 4, top + 4, width - 8, lanes[3] - 8),
            (x + 4, low + 4, width - 8, 80),
        ]
        stops = [(called, areas[0]), (named, areas[1]), (chosen, areas[2])]
        words = say(x + 14, 33, "bedrock_compare", "m c b a")
        words += say(x + width - 14, 33, "one call", "s d", "end")
        words += say(x + 14, 87, "temperature 0.2, effort high", "m n d")
    else:
        base, step = 50, 28 + 15 * 7.8
        spots, at = [], x + step + 8 * small
        for alias in LANES:
            spots.append((at, base))
            at += (len(alias) + 2) * small
        a, b, k, e, d = x + 16, x + 240, x + 416, x + 482, x + 636
        inner = (top + head + 2, row * len(LANES))
        cards = [(x, low, 398, 96), (x + 442, low, 398, 96)]
        stops = [
            (called, (x + 5, 25, width - 10, 40)),
            (named, (a - 9, inner[0], 214, inner[1])),
            (fitted, (b - 10, inner[0], 170, inner[1])),
            (sent, (k - 8, inner[0], 196, inner[1])),
            (back, (d - 10, inner[0], 208, inner[1])),
            (chosen, (x + 5, low + 5, 388, 86)),
        ]
        words = say(x + 16, base, "bedrock_compare", "m c b a")
        words += say(x + step, base, "models:", "m n d")
        words += say(at + 6, base, "temperature: 0.2", "m n d")
        words += say(at + 6 + 18 * small, base, "effort: high", "m n d")
        heads = (
            (a, "1", "Each name, its model id"),
            (b, "2", "Settings it takes"),
            (k - 4, "3", "One key, two endpoints"),
            (d, "4", "What comes back"),
        )
        for at, count, text in heads:
            words += pair(at, top + 24, "s b", count, text, ("d", ""))
    pic.add(*(pic.box(card, 10, "paper") for card in cards))
    pic.add(pic.frame(stops), words)
    pic.add(
        *(
            pic.line(f"M{x + 12} {num(y - 1)}h{width - 24}")
            for y in (rows if phone else rows[1:])
        ),
        *(say(*spot, alias, "m n") for spot, alias in zip(spots, LANES)),
    )

    # The one key and the two endpoints stand there all the time.
    if phone:
        pic.add(
            key(pic, x + 14, top + 19),
            say(x + 42, top + 23, "one Bedrock API key, four requests", "s b"),
        )
    else:
        tall = row * 3 - 14
        bar = (k, rows[0] + 6, 30, row * 4 - 12)
        middle = num(k + 19.5), num(rows[0] + row * 2 + 14)
        pic.add(
            pic.box(bar, 8, "canvas"),
            f'<g transform="rotate(-90 {middle[0]} {middle[1]})">'
            + say(*map(float, middle), "one Bedrock API key", "s b", "middle")
            + "</g>",
            f'<g transform="rotate(-90 {num(k + 15)} {num(rows[3] + 34)})">'
            + key(pic, k + 5, rows[3] + 34)
            + "</g>",
            pic.box((e, rows[0] + 6, 122, tall), 8, "canvas"),
            say(e + 61, rows[1] + 24, "Converse", "s b", "middle"),
            say(e + 61, rows[1] + 41, "bedrock-runtime", "m n d", "middle"),
            pic.box((e, rows[3] + 6, 122, row - 12), 8, "canvas"),
            say(e + 61, rows[3] + 24, "Chat Completions", "s b", "middle"),
            say(e + 61, rows[3] + 40, "bedrock-mantle", "m n d", "middle"),
        )

    # Row by row: the name, the id, the settings, the way, the answer.
    for i, alias in enumerate(LANES):
        y, late = rows[i], 0.12 * i
        model = BY_ALIAS[alias]
        left = x + 14 if phone else a
        place = (left, y + (18 if phone else 23))
        pic.add(
            pic.carry(
                named - 0.6,
                (*spots[i], 0, 0),
                (*place, 0, 0),
                say(*place, alias, "m c b"),
                late,
            ),
            pic.enter(
                named + 0.5 + late, say(left, place[1] + 17, model["id"], "m n d")
            ),
        )
        at = x + 14 if phone else b
        for j, (text, kept) in enumerate(settings(alias)):
            spot = (at + 17 * small * j, y + 52) if phone else (at, y + 23 + 17 * j)
            pic.add(setting(pic, *spot, text, kept, fitted + late, fitted + 0.9))
        good = i != BUSY
        text = "" if good else f"Error: {ERROR}"
        arrived = back + (0.2, 0.0, 0.5, 0.9)[i]
        if phone:
            end = "bedrock-mantle" if model.get("api") else "Converse"
            pic.add(
                pic.enter(sent + late, say(x + width - 14, y + 18, end, "s d", "end"))
            )
            mark = pic.check(left, y + 69) if good else pic.cross(left, y + 69)
            answer = say(
                left + 18,
                y + 73,
                model["name"] if good else text,
                "k b" if good else "k",
            )
            if good:
                answer += pic.bars(left + 150, y + 65, 138, 104, gap=7)
        else:
            mid = y + row / 2
            pic.add(
                rail(pic, b + 154, mid, k - b - 154, sent),
                rail(pic, k + 30, mid, e - k - 30, sent + 0.5),
                rail(pic, e + 122, mid, 22, arrived - 0.5),
            )
            mark = pic.check(d, y + 19) if good else pic.cross(d, y + 19)
            answer = say(d + 18, y + 23, model["name"], "k b")
            answer += (
                pic.bars(d + 18, y + 32, 150 - 14 * i, 112 + 8 * i, gap=8)
                if good
                else say(d + 18, y + 40, text, "s d")
            )
        pic.add(pic.enter(arrived, mark + answer))

    # Who decides: the agent sees the names, a judge does not.
    good = [name for i, name in enumerate(names) if i != BUSY]
    ends = (
        (
            cards[0],
            "bedrock_compare",
            "your agent decides",
            good,
            "It sees who wrote what.",
        ),
        (
            cards[1],
            "bedrock_judge",
            "a judge model decides",
            [f"Answer {letter}" for letter in "ABC"],
            "Shuffled, no names, 1 to 10 points each.",
        ),
    )
    for i, (card, tool, who, labels, note) in enumerate(ends):
        cx, cy, wide, _ = card
        pad = 14 if phone else 16
        pic.add(
            say(cx + pad, cy + 24, tool, "m c b" if i else "m c b a"),
            say(cx + wide - pad, cy + 24, who, "s b", "end"),
            say(cx + pad, cy + (76 if phone else 82), note, "s d"),
        )
        room = (wide - 2 * pad - 16) / 3
        chips = ""
        for j, label in enumerate(labels):
            chip = (cx + pad + (room + 8) * j, cy + (34 if phone else 36), room, 26)
            chips += pic.box(chip, 6, "canvas")
            chips += say(chip[0] + room / 2, chip[1] + 17.3, label, "s", "middle")
        pic.add(pic.enter(chosen + 0.1 + 0.9 * i, chips))
    if not phone:
        pic.add(say(x + 420, low + 52, "or", "s d", "middle"))
    kept = {
        alias: " and ".join(text for text, stays in settings(alias) if stays)
        or "neither setting"
        for alias in LANES
    }
    pic.write(
        "how-it-works",
        cards[1][1] + cards[1][3] + (10 if phone else 20),
        "One call, four different requests, one key",
        "bedrock_compare is called with four models, temperature 0.2 and effort high. "
        + " ".join(
            f"{alias} becomes {BY_ALIAS[alias]['id']} and gets {kept[alias]}."
            for alias in LANES
        )
        + " One Bedrock API key covers all of them. Three go to the Converse API, Gemma goes to "
        "Chat Completions on bedrock-mantle. Three answers come back, and Kimi K3.1 reports its own "
        f"error, {ERROR}, without stopping the others. With bedrock_compare your agent decides; with "
        "bedrock_judge a judge model scores the answers from 1 to 10, shuffled and without names.",
        sizes,
    )


def install_once(theme: str, phone: bool) -> None:
    install(INSTALL, theme, phone)


draw(install_once, how_it_works)
