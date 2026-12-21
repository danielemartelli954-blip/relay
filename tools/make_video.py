"""Render the Relay videos: animated scenes around real `relay` output.

Needs Pillow, ffmpeg and an installed `relay`. Run: python tools/make_video.py
`--stills sheet.png` draws one frame per scene instead. Every command of the CLI must appear,
or the script stops. The soundtrack is synthesised here, so it has no third-party rights.
"""
import math
import re
import struct
import subprocess
import sys
import tempfile
import wave
from functools import lru_cache
from pathlib import Path

from make_media import ASSETS, ROOT, Demo, font, sans, stamp, wrap
from PIL import Image, ImageDraw, ImageFilter

W, H, FPS = 1920, 1080, 30
BG, TEXT, MUTED, CYAN, BLUE, AMBER, GREEN, LINE = (
    "#080B12", "#EDF1F7", "#8C97AB", "#22D3EE", "#5B9BFF", "#F5B85C", "#4ADE9B", "#242E40")
MONO, STEP, ROWS, COLUMNS = 28, 40, 16, 100
TAGLINE = "Never lose context. Never start from zero."


def ease(x):
    x = min(1.0, max(0.0, x))
    return 1 - (1 - x) ** 3


# ---------------------------------------------------------------- drawing primitives

@lru_cache(maxsize=None)
def background():
    wide, high = W + 160, H + 120
    image = Image.new("RGB", (1, 2))
    image.putpixel((0, 0), (10, 14, 24))
    image.putpixel((0, 1), (6, 8, 14))
    image = image.resize((wide, high))
    for cx, cy, radius, colour, strength in ((0.12, 0.05, 0.55, (34, 211, 238), 46), (0.92, 0.95, 0.6, (59, 130, 246), 58),
                                             (0.75, 0.12, 0.3, (129, 92, 246), 26)):
        mask = Image.new("L", (208, 120), 0)
        for y in range(120):
            for x in range(208):
                d = math.hypot(x - cx * 208, y - cy * 120) / (radius * 208)
                mask.putpixel((x, y), int(strength * max(0.0, 1 - d) ** 2))
        image.paste(Image.new("RGB", image.size, colour), (0, 0), mask.resize(image.size, Image.BICUBIC))
    draw = ImageDraw.Draw(image)
    for y in range(20, high, 44):
        for x in range(20, wide, 44):
            draw.point((x, y), fill=(44, 56, 80))
    return image


def canvas(t):
    x, y = int(80 + 70 * math.sin(t / 9)), int(60 + 45 * math.cos(t / 11))
    return background().crop((x, y, x + W, y + H))


@lru_cache(maxsize=4096)
def words(text, size, colour, family="sans", bold=False):
    face = font(size, "consolab.ttf" if bold else "consola.ttf") if family == "mono" else sans(size, bold)
    box = face.getbbox(text or " ")
    layer = Image.new("RGBA", (int(face.getlength(text or " ")) + 4, max(box[3], int(size * 1.35)) + 4), (0, 0, 0, 0))
    ImageDraw.Draw(layer).text((0, 0), text, font=face, fill=colour)
    return layer


def put(image, layer, x, y, alpha=1.0, centre=False):
    if alpha <= 0:
        return
    if centre:
        x -= layer.width / 2
    mask = layer.getchannel("A")
    if alpha < 1:
        mask = mask.point(lambda v: int(v * alpha))
    image.paste(layer, (int(x), int(y)), mask)


@lru_cache(maxsize=64)
def panel(width, height, accent=None, radius=18):
    """A card with a soft shadow. The returned layer has a 50 px margin on every side."""
    layer = Image.new("RGBA", (width + 100, height + 100), (0, 0, 0, 0))
    ImageDraw.Draw(layer).rounded_rectangle([50, 66, width + 50, height + 66], radius, fill=(0, 0, 0, 170))
    layer = layer.filter(ImageFilter.GaussianBlur(24))
    draw = ImageDraw.Draw(layer)
    draw.rounded_rectangle([50, 50, width + 50, height + 50], radius, fill=(17, 23, 35, 250), outline=accent or LINE, width=2)
    return layer


@lru_cache(maxsize=4)
def terminal_frame(width, height):
    layer = panel(width, height).copy()
    draw = ImageDraw.Draw(layer)
    draw.line([52, 104, width + 48, 104], fill=LINE, width=2)
    for i, colour in enumerate(("#FF6B6B", "#F5B85C", "#4ADE9B")):
        draw.ellipse([80 + i * 28, 70, 94 + i * 28, 84], fill=colour)
    put(layer, words("relay", 20, MUTED, "mono"), width / 2 + 50, 66, centre=True)
    return layer


def segments(line):
    if line.startswith("$ "):
        rest = line[2:]
        head, _, tail = rest.partition(" ")
        return [("$ ", BLUE, False), (head, CYAN, True), (" " + tail if tail else "", TEXT, False)]
    if line.startswith(("# ", "(")):
        return [(line, MUTED, False)]
    if line.startswith(("CHECK AGAIN", "stale", "by hand")):
        return [(line, AMBER, False)]
    if line.startswith("## "):
        return [(line, CYAN, True)]
    for prefix, colour in (("ok ", GREEN), ("decided:", BLUE), ("open ", CYAN), ("next:", GREEN), ("changed since then:", BLUE),
                           ("last recorded:", BLUE)):
        if line.startswith(prefix):
            return [(prefix, colour, True), (line[len(prefix):], TEXT, False)]
    return [(line, TEXT, False)]


def code_line(image, line, x, y, alpha=1.0):
    step = font(MONO).getlength("m")
    column = 0
    for text, colour, bold in segments(line):
        if text:
            put(image, words(text, MONO, colour, "mono", bold), x + column * step, y, alpha)
            column += len(text)


@lru_cache(maxsize=None)
def mark_points():
    """The path of the logo, evenly spaced, on its 64 px grid."""
    points = [(16 + i / 2, 46) for i in range(23)]
    points += [(27 + 5 * math.sin(a), 41 + 5 * math.cos(a)) for a in [i * math.pi / 24 for i in range(13)]]
    points += [(32, 41 - i / 2) for i in range(37)]
    points += [(37 - 5 * math.cos(a), 23 - 5 * math.sin(a)) for a in [i * math.pi / 24 for i in range(13)]]
    return points + [(37 + i / 2, 18) for i in range(23)]


def logo(image, cx, cy, scale, progress=1.0, dot=1.0):
    """Draws the mark centred on (cx, cy), at three times the size for smooth edges."""
    size = int(64 * scale * 1.4)
    big = Image.new("RGBA", (size * 3, size * 3), (0, 0, 0, 0))
    draw = ImageDraw.Draw(big)
    s, off = scale * 3, size * 3 / 2 - 32 * scale * 3
    at = lambda p: (off + p[0] * s, off + p[1] * s)
    points = mark_points()
    shown = points[: max(1, int(len(points) * min(1.0, progress)))]
    for p in shown:
        x, y = at(p)
        draw.ellipse([x - 2.6 * s, y - 2.6 * s, x + 2.6 * s, y + 2.6 * s], fill=TEXT)
    draw.ellipse([at((9, 39)), at((23, 53))], fill=BG, outline=TEXT, width=int(5 * s))
    if dot > 0:
        r = 9.5 * dot
        draw.ellipse([at((48 - r, 18 - r)), at((48 + r, 18 + r))], fill=CYAN)
    put(image, big.resize((size, size), Image.LANCZOS), cx - size / 2, cy - size / 2)


# ---------------------------------------------------------------- scenes

class Scene:
    chapter = ""

    def __init__(self, key, seconds, en, it):
        self.key, self.seconds, self.en, self.it = key, seconds, en, it

    def frame(self, image, t):
        raise NotImplementedError


class Intro(Scene):
    def frame(self, image, t):
        logo(image, W / 2, 360, 5.2, ease(t / 1.6), ease((t - 1.4) / 0.5) * (1 + 0.15 * math.sin(min(1, max(0, t - 1.4)) * math.pi)))
        a = ease((t - 1.6) / 0.7)
        put(image, words("Relay", 150, TEXT, bold=True), W / 2, 545 + 30 * (1 - a), a, True)
        b = ease((t - 2.3) / 0.7)
        put(image, words(TAGLINE, 46, CYAN), W / 2, 760 + 20 * (1 - b), b, True)


class Problem(Scene):
    rows = ["Explain the project again.", "Read the same files again.", "Why was it done this way?", "Where did we stop?"]

    def frame(self, image, t):
        put(image, words("A new coding session.", 34, MUTED), 220, 150, ease(t / 0.5))
        for i, row in enumerate(self.rows):
            a = ease((t - 0.7 - i * 1.0) / 0.5)
            later = t > 0.7 + (i + 1) * 1.0 and i < 3
            put(image, words(row, 82, MUTED if later else TEXT, bold=True), 220 - 60 * (1 - a), 250 + i * 135, a)
        put(image, words("Relay remembers, on your machine.", 52, CYAN), 220, 850, ease((t - 5.2) / 0.6))


class Terminal(Scene):
    """Types each command, then reveals its real output line by line."""

    def __init__(self, key, chapter, headline, sub, blocks, it):
        self.chapter, self.sub, self.events = chapter, sub, []
        clock, used, screen = 1.0, 0, 0
        for block in blocks:
            lines = wrap(block, COLUMNS)[:ROWS]
            if used and used + 1 + len(lines) > ROWS:
                screen, used = screen + 1, 0
            row = used + 1 if used else 0
            typing = min(1.4, max(0.5, len(lines[0]) / 45))
            self.events.append((screen, row, lines[0], clock, typing))
            clock += typing + 0.3
            for i, line in enumerate(lines[1:], 1):
                self.events.append((screen, row + i, line, clock, 0))
                clock += 0.09
            clock += min(4.0, 1.0 + 0.22 * (len(lines) - 1))
            used = row + len(lines)
        super().__init__(key, clock + 0.6, f"{headline}. {sub}", it)
        self.headline = headline

    def frame(self, image, t):
        a = ease(t / 0.6)
        put(image, words(self.chapter.upper(), 24, CYAN, bold=True), 120, 62, a)
        put(image, words(self.headline, 62, TEXT, bold=True), 118, 98 + 30 * (1 - a), a)
        put(image, words(self.sub, 30, MUTED), 120, 196 + 20 * (1 - a), ease((t - 0.2) / 0.6))
        rise = ease((t - 0.25) / 0.7)
        top = 272 + int(60 * (1 - rise))
        put(image, terminal_frame(1680, 728), 70, top - 50, rise)
        current = max([e[0] for e in self.events if e[3] <= t] or [0])
        for screen, row, line, start, typing in self.events:
            if screen != current or t < start:
                continue
            y = top + 78 + row * STEP
            if typing:
                count = int(len(line) * min(1.0, (t - start) / typing))
                cursor = "▌" if t < start + typing + 0.25 else ""
                code_line(image, line[:count] + cursor, 164, y)
            else:
                code_line(image, line, 164 + 16 * (1 - ease((t - start) / 0.25)), y, ease((t - start) / 0.25))


class Cards(Scene):
    def __init__(self, key, seconds, chapter, headline, cards, it, columns=2, note=""):
        super().__init__(key, seconds, headline + ". " + " ".join(c[0] + "." for c in cards), it)
        self.chapter, self.headline, self.cards, self.columns, self.note = chapter, headline, cards, columns, note

    def frame(self, image, t):
        a = ease(t / 0.6)
        put(image, words(self.chapter.upper(), 24, CYAN, bold=True), 120, 62, a)
        put(image, words(self.headline, 62, TEXT, bold=True), 118, 98 + 30 * (1 - a), a)
        rows = math.ceil(len(self.cards) / self.columns)
        width = (1680 - 32 * (self.columns - 1)) // self.columns
        height = min(340, (720 - 32 * (rows - 1)) // rows)
        for i, (title, lines, accent) in enumerate(self.cards):
            b = ease((t - 0.4 - i * 0.22) / 0.6)
            x = 120 + (i % self.columns) * (width + 32)
            y = 240 + (i // self.columns) * (height + 32) + 40 * (1 - b)
            put(image, panel(width, height), x - 50, y - 50, b)
            if b > 0:
                put(image, Image.new("RGBA", (56, 6), accent), x + 32, y + 30, b)
            put(image, words(title, 36, TEXT, bold=True), x + 32, y + 52, b)
            for j, line in enumerate(lines):
                put(image, words(line, 25, MUTED, "mono" if line.startswith("relay ") else "sans"), x + 32, y + 116 + j * 38, b)
        put(image, words(self.note, 28, MUTED), W / 2, 994, ease((t - 2) / 0.6), True)


class Screens(Scene):
    """Real dashboard screenshots of the demo projects, one after another."""

    def __init__(self, key, chapter, headline, sub, shots, it, each=3.2):
        self.chapter, self.headline, self.sub = chapter, headline, sub
        self.shots = [(label, Image.open(ASSETS / "screenshots" / name).convert("RGB")) for name, label in shots]
        self.each = each
        super().__init__(key, 1.0 + each * len(self.shots), f"{headline}. {sub}", it)

    def frame(self, image, t):
        a = ease(t / 0.6)
        put(image, words(self.chapter.upper(), 24, CYAN, bold=True), 120, 62, a)
        put(image, words(self.headline, 62, TEXT, bold=True), 118, 98 + 30 * (1 - a), a)
        put(image, words(self.sub, 30, MUTED), 120, 196, ease((t - 0.2) / 0.6))
        index = min(len(self.shots) - 1, max(0, int((t - 0.6) // self.each)))
        local = t - 0.6 - index * self.each
        label, shot = self.shots[index]
        width = 1280
        frame = shot.resize((width, int(shot.height * width / shot.width)), Image.LANCZOS)
        frame = frame.crop((0, 0, width, min(frame.height, 700)))
        fade = ease(local / 0.4) if index or t > 0.6 else a
        put(image, panel(width + 24, frame.height + 24, CYAN), W // 2 - (width + 24) // 2, 290, fade)
        image.paste(Image.blend(image.crop((W // 2 - width // 2, 302, W // 2 + width // 2, 302 + frame.height)), frame, fade),
                    (W // 2 - width // 2, 302))
        put(image, words(label, 26, TEXT, bold=True), W // 2 - width // 2, 1010 - 0, fade)


class Closing(Scene):
    def __init__(self, key, seconds, headline, command, note, it):
        super().__init__(key, seconds, f"{headline}. {command}. {note}", it)
        self.headline, self.command, self.note = headline, command, note

    def frame(self, image, t):
        logo(image, W / 2, 250, 3.2)
        a = ease(t / 0.6)
        put(image, words(self.headline, 92, TEXT, bold=True), W / 2, 385 + 30 * (1 - a), a, True)
        b = ease((t - 0.6) / 0.6)
        width = int(font(36).getlength(self.command)) + 100
        put(image, panel(width, 96, CYAN), W / 2 - width / 2 - 50, 560, b)
        put(image, words(self.command, 36, CYAN, "mono"), W / 2, 637, b, True)
        put(image, words(self.note, 32, MUTED), W / 2, 790, ease((t - 1.1) / 0.6), True)


# ---------------------------------------------------------------- the story

def collect(demo):
    """Runs every command once, in an order that makes each output meaningful."""
    r = {}
    say = r.__setitem__
    mesh = demo.mesh
    say("init", demo.run("init", keep=14))
    say("status", demo.run("status", keep=10))
    say("task", demo.run("task", "Handle unknown items in total()", "--priority", "high", "--file", "shop/cart.py"))
    say("task2", demo.run("task", "Add a receipt footer", "--after", "t1"))
    say("task3", demo.run("task", "Try a coupon field"))
    say("block", demo.run("block", "t2", "--reason", "waiting for the design"))
    say("drop", demo.run("drop", "t3"))
    say("decision", demo.run("decision", "Prices in cents", "--reason", "no float rounding errors",
                             "--alternative", "floating point", "--at", "shop/cart.py:3"))
    say("fact", demo.run("fact", "total() raises KeyError for unknown items", "--file", "shop/cart.py"))
    say("why", demo.run("why", "shop/cart.py:3", keep=14))
    say("change", demo.change())
    say("update", demo.run("update", keep=14))
    say("brief", demo.run("brief", keep=13))
    say("verify", demo.run("verify", keep=10))
    say("confirm", demo.run("confirm", "f2"))
    say("search", demo.run("search", "cents", keep=10))
    say("impact", demo.run("impact", "shop/cart.py", keep=12))
    say("drift", demo.run("drift", keep=10))
    say("share", demo.run("share", "--summary", "Tiny shop. Unknown items still crash total()."))
    received = demo.folder / "received.link"
    received.write_bytes((demo.work / ".relay" / "handoff.link").read_bytes())
    say("check", demo.run("check", str(received), keep=8))
    say("handoff", demo.run("handoff", keep=8))
    say("export", demo.run("export", keep=8))
    say("home", demo.run(keep=14))
    say("context", demo.run("context", "--level", "tiny", keep=12))
    say("attempt", demo.run("attempt", "Return 0 for unknown items", "--lesson", "it hid real typos in item names",
                            "--file", "shop/cart.py"))
    say("preflight", demo.run("preflight", "shop/cart.py", keep=15))
    say("lessons", demo.run("lessons", "unknown", keep=6))
    say("save", demo.run("save", "Unknown items still crash total()", "--next", "Make total() skip unknown items"))
    say("checkpoint", demo.run("checkpoint", "Unknown items still crash total(); receipt footer blocked"))
    say("dashboard", ["$ relay dashboard", "# opens a local page on 127.0.0.1; the next scene shows real screenshots"])
    (demo.work / "spec.txt").write_text("Add a CSV export of orders\n\nRequirements:\n- one row per order\n"
                                        "- totals in cents\n", encoding="utf-8")  # as pasted from a chat
    say("work_create", demo.run("work", "create", "Add a CSV export of orders", "--goal", "Orders can be exported as CSV",
                                "--from", "chatgpt", "--text-file", "spec.txt", "--project", ".", "--to", "claude_code"))
    say("work_list", demo.run("work", "list"))
    say("work_show", demo.run("work", "show", demo_short(r["work_list"]), keep=7))
    say("mcp", ["$ relay mcp", "# an MCP server on standard input and output, started by the agent itself",
                "# 10 tools: read, start, note, report blocked, submit a result... none can approve or accept"])
    say("tutor", demo.run("companion", "tutor", "ask",
                          "spiegami questo errore: ModuleNotFoundError: No module named 'requests'"))
    say("done", demo.run("done", "t1"))
    say("resume", demo.run("resume", keep=13))
    say("history", demo.run("history", keep=12))
    say("digest", demo.run("digest", "--period", "7d", keep=8))
    say("stats", demo.run("stats", keep=10))
    say("benchmark", demo.run("benchmark", keep=10))
    say("backup", demo.run("backup"))
    saved = sorted((demo.work / ".relay" / "backups").iterdir())[-1]
    say("restore", demo.run("restore", str(saved.relative_to(demo.work)), keep=6))
    say("mesh_init", demo.run("mesh", "init", cwd=mesh))
    say("mesh_status", demo.run("mesh", "status", cwd=mesh, keep=8))
    say("core_change", demo.change_core())
    say("mesh_impact", demo.run("mesh", "impact", "shop-core", cwd=mesh, keep=13))
    say("mesh_sync", demo.run("mesh", "sync", cwd=mesh, keep=6))
    demo.core.write_text(demo.core.read_text(encoding="utf-8").replace("format_price", "format_amount"), encoding="utf-8")
    say("rename", ["# shop-core: format_price is renamed to format_amount"])
    say("mesh_migrate", demo.run("mesh", "migrate", "shop-core", cwd=mesh, keep=10))
    (demo.work / "shop" / "tax.py").write_text("def tax(total):\n    return total // 10\n", encoding="utf-8")
    say("new_file", ["# a new file appears: shop/tax.py"])
    say("autopilot_run", demo.run("autopilot", "run", "--once"))
    say("autopilot_status", demo.run("autopilot", "status", keep=8))
    say("autopilot_config", demo.run("autopilot", "config", keep=8))
    say("autopilot_logs", demo.run("autopilot", "logs", "--tail", "4"))
    say("hooks", demo.run("autopilot", "install-hooks", keep=8))
    say("config", demo.run("config", "recent_decisions", "5", keep=5))
    say("codex", demo.run("codex-skill", keep=9))
    say("agents", demo.run("agents-md", keep=9))
    say("doctor", demo.run("doctor", keep=14))
    say("uninstall", demo.run("uninstall", keep=10))
    return r


def demo_short(listing):
    """The id of the first package in `relay work list` output."""
    return listing[1].split()[0] if len(listing) > 1 else ""


def check_complete(r):
    reference = (ROOT / "docs" / "CLI_REFERENCE.md").read_text(encoding="utf-8")
    wanted = [m.split(" <")[0].split(" [")[0] for m in re.findall(r"^## `relay (.+?)`", reference, re.M)]
    shown = [block[0][len("$ relay "):] for block in r.values() if block[0].startswith("$ relay ")]
    missing = [name for name in wanted if not any(s == name or s.startswith(name + " ") for s in shown)]
    if missing:
        raise SystemExit(f"commands missing from the video: {missing}")


def story(r):
    def term(key, chapter, headline, sub, blocks, it):
        return Terminal(key, chapter, headline, sub, [r[b] for b in blocks], it)

    return [
        Intro("intro", 5.0, f"Relay. {TAGLINE}", "Relay. Non perdere il contesto, non ripartire da zero."),
        Problem("problem", 7.5, "A new session: explain again, read again. Relay remembers, on your machine.",
                "Nuova sessione: rispiegare, rileggere. Relay ricorda, sul tuo computer."),
        term("init", "Start", "Initialize once", "Files, decisions and risks are recorded on your machine.",
             ["init", "status"], "Si inizializza una volta: file, decisioni e rischi restano sul tuo computer."),
        term("tasks", "Project memory", "Tasks with real states", "Open, blocked, dropped: nothing gets lost.",
             ["task", "task2", "task3", "block", "drop"], "Attività aperte, bloccate o abbandonate: non si perde nulla."),
        term("facts", "Project memory", "Decisions and facts, with their source",
             "Why something was chosen, and what was rejected.", ["decision", "fact"],
             "Decisioni e fatti con la loro fonte: cosa si è scelto e cosa scartato."),
        term("why", "Code questions", "Why is this line like this?", "Recorded reasons and history. Nothing is guessed.",
             ["why"], "Perché questa riga è così? Solo motivi registrati e cronologia."),
        term("update", "Changes", "Only what changed", "Content hashes show what moved and which notes are in doubt.",
             ["change", "update"], "Solo ciò che è cambiato, e le note da ricontrollare."),
        term("brief", "Changes", "Stale notes speak up", "Verify them, then confirm the ones that still hold.",
             ["brief", "verify", "confirm"], "Le note superate si fanno notare: si verificano e si confermano."),
        term("search", "Code questions", "Search, impact and drift",
             "Find a note, see who imports a file, spot outdated docs.", ["search", "impact", "drift"],
             "Cercare, vedere chi usa un file, trovare documentazione superata."),
        term("share", "Handoff", "One small file to hand over", "Whoever receives it checks it against their code.",
             ["share", "check"], "Un piccolo file da passare: chi lo riceve lo controlla sul suo codice."),
        term("export", "Handoff", "Or a document for people", "A readable handoff, and an export.",
             ["handoff", "export"], "Oppure un documento leggibile per le persone."),
        term("work", "Work Exchange", "Hand work between AI tools",
             "A task from a chat becomes a package. It waits until a person approves it.",
             ["work_create", "work_list", "work_show"],
             "Un compito preso da una chat diventa un pacchetto, e aspetta che una persona lo approvi."),
        term("mcp", "Work Exchange", "Agents connect over MCP",
             "They read, start and submit. Only a person approves or accepts. Relay checks which files really changed.",
             ["mcp"], "Gli agenti si collegano via MCP. Solo una persona approva o accetta; Relay controlla i file cambiati."),
        term("tutor", "Companion (experimental)", "A tutor that says what it knows",
             "Answers locally where Relay really knows, and says so when it needs an AI provider. Italian only for now.",
             ["tutor"], "Un tutor che risponde in locale quando sa davvero, e lo dice quando serve un provider. Sperimentale."),
        term("home", "Next session", "Just type relay", "Where the project stands, and what to type next.",
             ["home", "context"], "Basta scrivere relay: a che punto è il progetto e cosa fare dopo."),
        term("preflight", "Before a change", "Look before you edit",
             "Decisions to respect, past failures, importers and tests.", ["attempt", "preflight", "lessons"],
             "Prima di modificare: decisioni da rispettare, tentativi falliti, chi importa il file, quali test."),
        term("checkpoint", "Before a change", "Save where you are", "A short checkpoint, not a transcript.",
             ["checkpoint", "dashboard"], "Un checkpoint breve di dove sei arrivato, non una trascrizione."),
        Screens("dashboard", "Dashboard", "The same memory, in your browser",
                "Local only: 127.0.0.1, a token per run, no internet.", [
                    ("dashboard-overview-dark.png", "Overview: activity, inbox, projects"),
                    ("dashboard-inbox-dark.png", "Relay Inbox: what needs a person, and why"),
                    ("dashboard-work-dark.png", "Work between tools: packages, their state, what waits for you"),
                    ("dashboard-memory-dark.png", "Memory: facts with their source and evidence"),
                    ("dashboard-knowledge-dark.png", "Knowledge graph: memory linked to files"),
                    ("dashboard-lessons-light.png", "Lessons, checkpoints and preflight"),
                    ("dashboard-context-light.png", "Context Inspector: exactly what the next session gets"),
                    ("dashboard-mesh-dark.png", "Mesh: which project uses which"),
                    ("dashboard-system-light.png", "System: doctor, integrations, autopilot"),
                    ("dashboard-companion-light.png", "Companion (experimental): the optional desktop mascot"),
                ], "La stessa memoria nel browser, solo in locale: panoramica, inbox, grafo, lezioni, contesto."),
        term("resume", "Next session", "Where were we?", "The next session starts from a short brief.",
             ["done", "resume"], "Dove eravamo? La sessione successiva parte da un breve riassunto."),
        term("history", "Insight", "The project's story", "History and a digest of any period.",
             ["history", "digest"], "La storia del progetto e il resoconto di un periodo."),
        term("stats", "Insight", "Honest numbers", "Rough text sizes, clearly labelled as estimates.",
             ["stats", "benchmark"], "Numeri onesti: stime di testo, dichiarate come tali."),
        term("mesh", "Mesh", "Several projects, one view", "See who uses what you are about to change.",
             ["mesh_init", "mesh_status", "core_change", "mesh_impact"], "Più progetti insieme: chi usa ciò che cambi."),
        term("migrate", "Mesh", "Preview a migration", "Renames are proposed first, applied only when you ask.",
             ["mesh_sync", "rename", "mesh_migrate"], "Le rinomine si vedono in anteprima, si applicano solo su richiesta."),
        term("autopilot", "Autopilot", "Stays up to date by itself", "Local updates. No AI calls, no network.",
             ["new_file", "autopilot_run", "autopilot_status", "autopilot_config", "autopilot_logs"],
             "Si aggiorna da solo, in locale, senza chiamate all'IA."),
        term("hooks", "Autopilot", "Git hooks and settings", "Previewed before anything is written.",
             ["hooks", "config"], "Hook Git e impostazioni, sempre in anteprima."),
        term("care", "Safety", "Back up, restore, check", "Your state is yours: copy it, recover it, inspect it.",
             ["backup", "restore", "doctor"], "Copia, ripristino e controllo dello stato."),
        term("uninstall", "Safety", "Leaving is easy", "It lists what it would delete, then waits.",
             ["uninstall"], "Uscire è facile: elenca cosa cancellerebbe e aspetta."),
        term("agents", "Agents", "Plug in your agent", "Both are previews: nothing is written until you say so.",
             ["codex", "agents"], "Collega il tuo agente: nulla viene scritto senza il tuo sì."),
        Cards("integrations", 8.5, "Agents", "Where it works", [
            ("Claude Code", ["Plugin with the /relay skill", "Work Exchange over MCP", "Brief when a session starts",
                             "Verified with 2.1.352"], GREEN),
            ("Codex, Gemini CLI", ["Skill: relay codex-skill --write", "MCP: relay mcp", "Not verified yet"], AMBER),
            ("Any terminal", ["The same CLI for every agent", "relay agents-md", "Tested on Windows"], BLUE),
        ], "Claude Code verificato; Codex e Gemini CLI non ancora verificati; qualsiasi terminale.", columns=3),
        Cards("privacy", 8.0, "Privacy", "Your code stays yours", [
            ("No AI API", ["Your agent does the reasoning"], CYAN),
            ("No network", ["Relay itself makes no requests"], BLUE),
            ("Never runs your code", ["Files are read and parsed only"], GREEN),
            ("Never commits or pushes", ["Git is only read"], AMBER),
        ], "Niente API di IA, nessuna rete, non esegue il codice, non fa commit né push.",
              note="Secret files are skipped by name. It is not a secret scanner."),
        Cards("all", 11.0, "Everything", "All of Relay", [
            ("Memory", ["init · update · fact · confirm", "decision · task · block", "done · drop"], CYAN),
            ("Continuity", ["resume · brief · context · share", "handoff · export · check", "checkpoint · dashboard"], BLUE),
            ("Code", ["why · impact · drift · preflight", "verify · search", "attempt · lessons"], GREEN),
            ("Work Exchange", ["work create · list · show", "approve · accept · rework", "mcp · browser bridge"], AMBER),
            ("Mesh · Autopilot", ["mesh init · status · sync", "impact · migrate", "autopilot run · status · logs"], CYAN),
            ("Care", ["digest · history · status · stats", "benchmark · doctor · backup", "restore · config · uninstall"], BLUE),
        ], "Tutto Relay: memoria, continuità, codice, Work Exchange, mesh, autopilot, cura.", columns=3,
              note="And for your agent: codex-skill, agents-md"),
        Closing("end", 7.0, "Relay", "pip install .   then   relay init",
                "Local. Open source (MIT). Pre-release, not yet on PyPI.",
                "Relay. Locale, open source, pre-release. Non ancora su PyPI."),
    ]


SHORT = ("intro", "problem", "init", "update", "preflight", "dashboard", "resume", "share", "work", "all", "end")


# ---------------------------------------------------------------- output

def soundtrack(path: Path):
    """A quiet four-chord pad, 16 seconds, looped by ffmpeg."""
    rate, chord = 22050, 4.0
    chords = ((220.0, 261.63, 329.63), (174.61, 220.0, 261.63), (196.0, 246.94, 293.66), (164.81, 196.0, 246.94))
    samples = bytearray()
    for i in range(int(rate * chord * len(chords))):
        t = i / rate
        index, local = int(t // chord), t % chord
        value = 0.0
        for k in (index, index - 1):
            since = local if k == index else local + chord
            gain = min(1.0, since / 1.2) * min(1.0, max(0.0, (chord + 1.2 - since) / 1.2))
            if gain:
                notes = chords[k % len(chords)]
                value += gain * sum(math.sin(2 * math.pi * f * t) + 0.4 * math.sin(2 * math.pi * (f * 2.003) * t) for f in notes)
                value += gain * 1.2 * math.sin(2 * math.pi * notes[0] / 2 * t)
        pulse = math.exp(-8 * (t % 0.5)) * math.sin(2 * math.pi * chords[index][(int(t * 2) % 3)] * 2 * t)
        samples += struct.pack("<h", int(max(-1, min(1, value / 9 + pulse * 0.07)) * 15000))
    with wave.open(str(path), "wb") as out:
        out.setnchannels(1)
        out.setsampwidth(2)
        out.setframerate(rate)
        out.writeframes(bytes(samples))


def compose(scene, t, clock, total):
    image = canvas(clock)
    scene.frame(image, t)
    edge = min(ease(t / 0.35), ease((scene.seconds - t) / 0.35))
    if edge < 1:
        image = Image.blend(canvas(clock), image, edge)
    draw = ImageDraw.Draw(image)
    draw.rectangle([0, H - 5, W, H], fill="#161D2B")
    draw.rectangle([0, H - 5, int(W * clock / total), H], fill=CYAN)
    if isinstance(scene, Terminal):
        put(image, words("Real command output, redrawn from a demo project", 20, "#66728A"), W - 560, 1030)
    return image


def render(scenes, target: Path, music: Path):
    total = sum(s.seconds for s in scenes)
    command = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
               "-i", "-", "-stream_loop", "-1", "-i", str(music), "-map", "0:v", "-map", "1:a", "-t", f"{total:.2f}",
               "-af", f"volume=1.25,afade=t=in:d=2,afade=t=out:st={total - 3:.2f}:d=3", "-c:v", "libx264", "-crf", "23",
               "-preset", "medium", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "96k", "-movflags", "+faststart", str(target)]
    encoder = subprocess.Popen(command, stdin=subprocess.PIPE)
    start = 0.0
    for scene in scenes:
        for n in range(int(scene.seconds * FPS)):
            t = n / FPS
            encoder.stdin.write(compose(scene, t, start + t, total).tobytes())
        start += scene.seconds
    encoder.stdin.close()
    if encoder.wait():
        raise SystemExit("ffmpeg failed")
    return total


def texts(videos):
    folder = ASSETS / "demo"
    for language, heading in (("en", "Narration (English)"), ("it", "Testo della voce (italiano)")):
        document = [f"# {heading}", ""]
        for name, scenes in videos.items():
            clock, rows, listed = 0.0, [], []
            for i, scene in enumerate(scenes, 1):
                said = getattr(scene, language)
                rows.append(f"{i}\n{stamp(clock)} --> {stamp(clock + scene.seconds)}\n{said}\n")
                listed.append(f"- **{stamp(clock, False)}** {said}")
                clock += scene.seconds
            (folder / f"{name}-{language}.srt").write_text("\n".join(rows), encoding="utf-8")
            document += [f"## {name} ({stamp(clock, False)})", "", *listed, ""]
        (folder / f"narration-{language}.md").write_text("\n".join(document), encoding="utf-8")


def main():
    with tempfile.TemporaryDirectory() as temp:
        temp = Path(temp).resolve()
        r = collect(Demo(temp))
        check_complete(r)
        (ASSETS / "demo" / "demo-output.txt").write_text("\n".join(x for block in r.values() for x in [*block, ""]), encoding="utf-8")
        scenes = story(r)
        if "--stills" in sys.argv:
            sheet = Image.new("RGB", (4 * 480, math.ceil(len(scenes) / 4) * 270))
            for i, scene in enumerate(scenes):
                still = compose(scene, scene.seconds - 0.5, 20.0, 100.0)
                sheet.paste(still.resize((480, 270), Image.LANCZOS), (i % 4 * 480, i // 4 * 270))
            sheet.save(sys.argv[sys.argv.index("--stills") + 1])
            print(f"{len(scenes)} scenes, {sum(s.seconds for s in scenes):.0f} s")
            return
        music = temp / "pad.wav"
        soundtrack(music)
        videos = {"full-walkthrough": scenes, "short-demo": [s for s in scenes if s.key in SHORT]}
        for name, chosen in videos.items():
            print(f"{name}: {render(chosen, ASSETS / 'demo' / f'{name}.mp4', music):.0f} s")
        texts(videos)
        thumb = compose(scenes[0], 4.0, 4.0, 1e9)
        draw = ImageDraw.Draw(thumb)
        draw.ellipse([890, 870, 1030, 1010], fill=CYAN)
        draw.polygon([(942, 905), (942, 975), (1000, 940)], fill=BG)
        thumb.resize((1280, 720), Image.LANCZOS).save(ASSETS / "demo" / "video-thumbnail.png", optimize=True)


if __name__ == "__main__":
    main()
