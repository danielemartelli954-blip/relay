"""Rebuild the still images and the GIF in assets/ from real `relay` output.

Videos: tools/make_video.py. Needs Pillow and an installed `relay` (or RELAY_BIN=path). Run: python tools/make_media.py
The terminal pictures are renderings of captured output, not screen recordings.
"""
import os
import shutil
import subprocess
import tempfile
import textwrap
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets"
BG, SURFACE, LINE, TEXT, MUTED, CYAN, BLUE, AMBER = (
    "#0B0E14", "#131822", "#232B3A", "#E8ECF2", "#8B95A7", "#22D3EE", "#3B82F6", "#F2B45A")
TAGLINE = "Never lose context. Never start from zero."


def font(size, name="consola.ttf"):
    for candidate in (name, "DejaVuSansMono.ttf", "Menlo.ttc"):
        try:
            return ImageFont.truetype(candidate, size)
        except OSError:
            continue
    return ImageFont.load_default(size)


def sans(size, bold=False):
    return font(size, "segoeuib.ttf" if bold else "segoeui.ttf")


# ---------------------------------------------------------------- brand

def mark(color_line, color_dot, back=None):
    """Two states joined by one continuous path: the hand-over."""
    bg = f'<rect width="64" height="64" rx="12" fill="{back}"/>' if back else ""
    return (f'{bg}<path d="M16 46 H27 Q32 46 32 41 V23 Q32 18 37 18 H48" fill="none" stroke="{color_line}" '
            f'stroke-width="5" stroke-linecap="round"/><circle cx="16" cy="46" r="7" fill="none" stroke="{color_line}" '
            f'stroke-width="5"/><circle cx="48" cy="18" r="9.5" fill="{color_dot}"/>')


def svg(width, height, body):
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}">{body}</svg>\n'


def lockup(line, dot, word):
    return svg(236, 64, mark(line, dot) + f'<text x="76" y="44" font-family="Segoe UI, system-ui, sans-serif" '
                                          f'font-size="38" font-weight="600" fill="{word}">relay</text>')


def brand():
    folder = ASSETS / "branding"
    folder.mkdir(parents=True, exist_ok=True)
    files = {
        "relay-icon.svg": svg(64, 64, mark(TEXT, CYAN, BG)),
        "relay-symbol.svg": svg(64, 64, mark("currentColor", "currentColor")),
        "relay-logo-dark.svg": lockup(TEXT, CYAN, TEXT),
        "relay-logo-light.svg": lockup("#0B0E14", "#0891B2", "#0B0E14"),
        "relay-logo.svg": lockup("#0891B2", "#0891B2", "#64748B"),
    }
    for name, text in files.items():
        (folder / name).write_text(text, encoding="utf-8")


def draw_mark(draw, x, y, s, line=TEXT, dot=CYAN):
    p = lambda a, b: (x + a * s, y + b * s)
    path = [p(16, 46), p(28, 46), p(31, 44), p(32, 40), p(32, 24), p(33, 20), p(36, 18), p(48, 18)]
    draw.line(path, fill=line, width=int(5 * s), joint="curve")
    draw.ellipse([p(9, 39), p(23, 53)], fill=BG, outline=line, width=int(5 * s))
    draw.ellipse([p(38.5, 8.5), p(57.5, 27.5)], fill=dot)


def social_preview():
    image = Image.new("RGB", (1280, 640), BG)
    draw = ImageDraw.Draw(image)
    draw_mark(draw, 76, 92, 1.7)
    draw.text((200, 102), "Relay", font=sans(58, True), fill=TEXT)
    draw.text((80, 236), "Never lose context.", font=sans(62, True), fill=TEXT)
    draw.text((80, 312), "Never start from zero.", font=sans(62, True), fill=CYAN)
    draw.text((82, 420), "Local memory and handoffs for AI coding sessions", font=sans(28), fill=MUTED)
    draw.text((82, 540), "$ relay resume", font=font(28), fill=BLUE)
    for i, (x, y, label) in enumerate([(900, 120, "session 1"), (1040, 300, "handoff.link"), (900, 480, "session 2")]):
        draw.rounded_rectangle([x, y, x + 180, y + 62], 8, fill=SURFACE, outline=CYAN if i == 1 else LINE, width=2)
        draw.text((x + 90, y + 31), label, font=font(21), fill=TEXT, anchor="mm")
    draw.line([(990, 182), (990, 331), (1040, 331)], fill=CYAN, width=3)
    draw.line([(1130, 362), (1130, 511), (1080, 511)], fill=CYAN, width=3)
    image.save(ASSETS / "branding" / "social-preview.png", optimize=True)


def diagram(name, width, height, boxes, arrows):
    body = [f'<rect width="{width}" height="{height}" fill="{BG}"/>']
    for x1, y1, x2, y2 in arrows:
        body.append(f'<path d="M{x1} {y1} L{x2} {y2}" stroke="{CYAN}" stroke-width="2" marker-end="url(#a)"/>')
    for x, y, w, h, title, note, strong in boxes:
        body.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" fill="{SURFACE}" stroke="{CYAN if strong else LINE}"/>'
                    f'<text x="{x + w / 2}" y="{y + 28}" text-anchor="middle" fill="{TEXT}" font-size="18" font-weight="600">{title}</text>'
                    f'<text x="{x + w / 2}" y="{y + 50}" text-anchor="middle" fill="{MUTED}" font-size="13">{note}</text>')
    head = (f'<defs><marker id="a" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto">'
            f'<path d="M0 0 L8 4 L0 8 Z" fill="{CYAN}"/></marker></defs>'
            '<g font-family="Segoe UI, system-ui, sans-serif">')
    folder = ASSETS / "diagrams"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / name).write_text(svg(width, height, head + "".join(body) + "</g>"), encoding="utf-8")


def diagrams():
    diagram("architecture.svg", 720, 560, [
        (210, 20, 300, 66, "Your project", "files are read, never executed", False),
        (60, 130, 600, 66, "Relay engine (runs on your machine)", "no AI API, no network", True),
        (60, 240, 190, 66, "Change detection", "content hashes", False),
        (265, 240, 190, 66, "Memory", "facts, decisions, tasks", False),
        (470, 240, 190, 66, "Code parser", "Tree-sitter", False),
        (210, 350, 300, 66, ".relay/", "local SQLite state and handoff.link", True),
        (210, 462, 300, 66, "Your coding agent", "does the reasoning, calls the CLI", False),
    ], [(360, 86, 360, 126), (155, 196, 155, 236), (360, 196, 360, 236), (565, 196, 565, 236),
        (155, 306, 300, 346), (360, 306, 360, 346), (565, 306, 420, 346), (360, 416, 360, 458)])
    diagram("workflow.svg", 720, 190, [
        (10, 60, 150, 66, "init", "once", False), (190, 60, 150, 66, "update", "only what changed", False),
        (370, 60, 150, 66, "share", "handoff.link", True), (550, 60, 160, 66, "resume", "next session", False),
    ], [(160, 93, 187, 93), (340, 93, 367, 93), (520, 93, 547, 93)])


# ---------------------------------------------------------------- terminal

def wrap(lines, columns):
    out = []
    for line in lines:
        out += textwrap.wrap(line, columns, subsequent_indent="  ", replace_whitespace=False,
                             drop_whitespace=False) or [""]
    return out


def terminal(lines, size, font_size, caption="", sub=""):
    width, height = size
    image = Image.new("RGB", size, BG)
    draw = ImageDraw.Draw(image)
    pad, top = width // 40, 0
    if caption:
        draw.text((pad * 2, pad), caption, font=sans(int(font_size * 1.35), True), fill=TEXT)
        top = int(font_size * 2.4)
    box = [pad, pad + top, width - pad, height - pad - (int(font_size * 2.2) if sub else 0)]
    draw.rounded_rectangle(box, 10, fill=SURFACE, outline=LINE, width=2)
    for i in range(3):
        cx = box[0] + 24 + i * 22
        draw.ellipse([cx - 6, box[1] + 14, cx + 6, box[1] + 26], fill=LINE)
    draw_mark(draw, box[2] - 62, box[1] + 2, 0.75)
    mono = font(font_size)
    step = int(font_size * 1.42)
    columns = int((box[2] - box[0] - 48) / mono.getlength("m"))
    rows = (box[3] - box[1] - 58) // step
    for i, line in enumerate(wrap(lines, columns)[-rows:]):
        color = CYAN if line.startswith("$ ") else AMBER if line.startswith(("CHECK AGAIN", "stale:", "by hand:")) else TEXT
        if line.startswith("# ") or line.startswith("("):
            color = MUTED
        draw.text((box[0] + 24, box[1] + 46 + i * step), line, font=mono, fill=color)
    if sub:
        draw.text((width / 2, height - pad - font_size * 0.6), sub, font=sans(int(font_size * 1.05)), fill=MUTED, anchor="mm")
    return image


# ---------------------------------------------------------------- demo project

class Demo:
    """A throwaway shop, plus two linked projects for mesh. Real commands run in it."""

    def __init__(self, folder: Path):
        self.folder = folder
        self.work = folder / "shop"
        shutil.copytree(ROOT / "examples" / "demo", self.work, ignore=shutil.ignore_patterns("__pycache__", ".relay"))
        self.git("init", "-q")
        self.git("add", "-A")
        self.git("commit", "-qm", "Start the demo shop")
        self.mesh = folder / "workspace"
        (self.mesh / "shop-core" / "shopcore").mkdir(parents=True)
        (self.mesh / "shop-api" / "tests").mkdir(parents=True)
        self.core = self.mesh / "shop-core" / "shopcore" / "money.py"
        self.core.write_text("def format_price(cents):\n    return f'{cents / 100:.2f}'\n", encoding="utf-8")
        (self.mesh / "shop-api" / "app.py").write_text(
            "from shopcore.money import format_price\n\nprint(format_price(300))\n", encoding="utf-8")
        (self.mesh / "shop-api" / "tests" / "test_app.py").write_text("import app\n", encoding="utf-8")
        self.env = {**os.environ, "RELAY_HOME": str(folder / "home"), "RELAY_COMPANION_HOME": str(folder / "companion"),
                    "PYTHONIOENCODING": "utf-8", "COLUMNS": "100"}
        if os.environ.get("RELAY_BIN"):  # the relay being filmed is also the one on PATH, not an older install
            self.env["PATH"] = str(Path(os.environ["RELAY_BIN"]).resolve().parent) + os.pathsep + self.env.get("PATH", "")

    def git(self, *args):
        subprocess.run(["git", "-c", "user.name=Demo", "-c", "user.email=demo@example.com", *args],
                       cwd=self.work, check=True, capture_output=True)

    def run(self, *args, cwd=None, keep=None):
        """(command line, output lines) of a real run. `keep` trims long output and says so."""
        cwd = cwd or self.work
        done = subprocess.run([os.environ.get("RELAY_BIN", "relay"), *args], cwd=cwd, env=self.env, capture_output=True, encoding="utf-8")
        text = (done.stdout + done.stderr).replace(str(cwd), ".").replace(str(self.folder), ".")
        if os.environ.get("RELAY_BIN"):  # where relay is installed on this machine is not part of the demo
            text = text.replace(str(Path(os.environ["RELAY_BIN"]).resolve().parent), "<venv>/Scripts")
        text = text.replace(str(Path.home()), "~").replace("\\", "/")
        lines = text.rstrip().split("\n")
        if "Traceback" in text:
            raise RuntimeError(f"relay {args} failed:\n{text}")
        if keep and len(lines) > keep:
            lines = lines[:keep] + [f"(... {len(lines) - keep} more lines)"]
        # The command line is shown too: it gets the same scrubbing as the output.
        words = [a.replace(str(self.folder), ".").replace("\\", "/") for a in args]
        shown = "$ relay " + " ".join(f'"{a}"' if " " in a else a for a in words)
        if any(mark in row for row in [shown, *lines] for mark in (str(Path.home()), Path.home().as_posix())):
            raise RuntimeError(f"a private path would be shown by relay {args}")
        return [shown, *lines]

    def change(self):
        cart = self.work / "shop" / "cart.py"
        cart.write_text(cart.read_text(encoding="utf-8").replace("450", "480"), encoding="utf-8")
        (self.work / "shop" / "discount.py").write_text(
            "def discount(total):\n    return total * 9 // 10\n", encoding="utf-8")
        return ["# cake now costs 480, and shop/discount.py is new"]

    def change_core(self):
        self.core.write_text("def format_price(cents, currency='EUR'):\n    return f'{cents / 100:.2f} {currency}'\n",
                             encoding="utf-8")
        return ["# shop-core: format_price gets a currency"]


def everyday(demo: Demo) -> dict:
    """The daily path on a fresh copy of the shop: save with a next step, change code, save again, resume, share,
    check. Used by the GIF and the cli-*.png stills."""
    r = {}
    r["init"] = demo.run("init")
    r["task"] = demo.run("task", "Handle unknown items in total()", "--priority", "high")
    r["fact"] = demo.run("fact", "Cake costs 450 cents", "--file", "shop/cart.py")
    r["attempt"] = demo.run("attempt", "Tried float prices", "--lesson", "totals were off by a cent")
    r["save1"] = demo.run("save", "Cart totals work", "--next", "Make total() skip unknown items")
    r["change"] = demo.change()
    r["save2"] = demo.run("save", "Discount module added")
    r["resume"] = demo.run("resume")
    r["share"] = demo.run("share")
    received = demo.folder / "received.link"
    shutil.copy(demo.work / ".relay" / "handoff.link", received)
    r["check"] = demo.run("check", str(received))
    spec = ("Add a CSV export of orders\n\nRequirements:\n- one row per order\n- totals in cents\n\n"
            "Acceptance criteria:\n- a test covers an empty order list")
    (demo.work / "spec.txt").write_text(spec, encoding="utf-8")  # as pasted from a chat
    r["work_create"] = demo.run("work", "create", "Add a CSV export of orders", "--goal", "Orders can be exported as CSV",
                                "--from", "chatgpt", "--text-file", "spec.txt", "--project", ".", "--to", "claude_code")
    r["work_list"] = demo.run("work", "list")
    short = r["work_list"][1].split()[0] if len(r["work_list"]) > 1 else ""
    r["work_show"] = demo.run("work", "show", short, keep=22)
    r["tutor"] = demo.run("companion", "tutor", "ask", "spiegami questo errore: ModuleNotFoundError: No module named 'requests'")
    return r


def story(demo: Demo) -> dict:
    """Every command once, in order. Keys are used by the screenshots and the videos."""
    r = {}
    r["init"] = demo.run("init")
    r["task"] = demo.run("task", "Handle unknown items in total()", "--priority", "high", "--file", "shop/cart.py")
    r["decision"] = demo.run("decision", "Prices in cents", "--reason", "no float rounding errors", "--at", "shop/cart.py:3")
    r["fact"] = demo.run("fact", "total() raises KeyError for unknown items", "--file", "shop/cart.py")
    r["why"] = demo.run("why", "shop/cart.py:3", keep=20)
    r["change"] = demo.change()
    r["update"] = demo.run("update")
    r["brief"] = demo.run("brief", keep=12)
    r["confirm"] = demo.run("confirm", "f2")
    r["impact"] = demo.run("impact", "shop/cart.py")
    r["drift"] = demo.run("drift")
    r["share"] = demo.run("share", "--summary", "Tiny shop. Unknown items still crash total().")
    received = demo.folder / "received.link"
    shutil.copy(demo.work / ".relay" / "handoff.link", received)
    r["check"] = demo.run("check", str(received))
    r["resume"] = demo.run("resume", keep=12)
    r["done"] = demo.run("done", "t1")
    r["history"] = demo.run("history")
    r["digest"] = demo.run("digest", "--period", "7d")
    r["digest_file"] = (demo.work / ".relay" / "digest.md").read_text(encoding="utf-8").rstrip().split("\n")[:16]
    r["benchmark"] = demo.run("benchmark")
    r["mesh_init"] = demo.run("mesh", "init", cwd=demo.mesh)
    r["core_change"] = demo.change_core()
    r["mesh_impact"] = demo.run("mesh", "impact", "shop-core", cwd=demo.mesh, keep=10)
    r["autopilot"] = demo.run("autopilot", "run", "--once") + demo.run("autopilot", "status")
    r["hooks"] = demo.run("autopilot", "install-hooks")
    r["doctor"] = demo.run("doctor")
    return r


def screenshots(r):
    folder = ASSETS / "screenshots"
    folder.mkdir(parents=True, exist_ok=True)
    shots = {
        "initial-audit": r["init"] + [""] + r["decision"] + r["fact"],
        "incremental-update": r["change"] + r["update"],
        "handoff": r["share"] + [""] + r["check"] + [""] + r["resume"],
        "mesh-impact": r["mesh_init"] + [""] + r["core_change"] + r["mesh_impact"],
        "project-digest": r["digest"] + [""] + r["digest_file"],
    }
    for name, lines in shots.items():
        columns = 90
        height = 140 + int(20 * 1.42) * (len(wrap(lines, columns)) + 1)
        terminal(lines, (1100, height), 20).quantize(64).save(folder / f"{name}.png", optimize=True)


def cli_stills(e):
    """The three README stills of the daily path, from the same run as the GIF."""
    folder = ASSETS / "screenshots"
    shots = {"cli-save": e["save1"] + [""] + e["change"] + e["save2"], "cli-resume": e["resume"],
             "cli-handoff": e["share"] + [""] + e["check"],
             "cli-work-exchange": e["work_create"] + [""] + e["work_list"] + [""] + e["work_show"],
             "cli-tutor": ["# Experimental. The tutor answers in Italian for now; this one needed no AI provider."]
             + e["tutor"]}
    for name, lines in shots.items():
        height = 140 + int(20 * 1.42) * (len(wrap(lines, 100)) + 1)
        terminal(lines, (1280, max(height, 360)), 20).quantize(64).save(folder / f"{name}.png", optimize=True)


# ---------------------------------------------------------------- animation and video

def gif(r):
    size, frames, times, screen = (960, 540), [], [], []

    def add(caption, ms):
        frames.append(terminal(screen, size, 20, caption).quantize(64))
        times.append(ms)

    for caption, key, ms in [("Initialize once", "init", 2200), ("Save when you stop", "save1", 2400),
                             ("Change the code", "change", 1400), ("Save again: the next step is kept", "save2", 2800),
                             ("Next session: where were we?", "resume", 4600), ("Hand it over", "share", 2200),
                             ("The receiver checks it", "check", 2200),
                             ("Hand a task to another AI tool", "work_create", 2600),
                             ("It waits until a person approves it", "work_list", 3000)]:
        if key in ("save1", "resume", "share", "work_create"):
            screen.clear()
        screen.append(r[key][0])
        add(caption, 500)
        screen.extend(r[key][1:])
        add(caption, ms)
    folder = ASSETS / "demo"
    folder.mkdir(parents=True, exist_ok=True)
    frames[0].save(folder / "relay-demo.gif", save_all=True, append_images=frames[1:], duration=times, loop=0, optimize=True)
    return sum(times) / 1000


def stamp(seconds, comma=True):
    ms = int(round(seconds * 1000))
    text = f"{ms // 3600000:02}:{ms // 60000 % 60:02}:{ms // 1000 % 60:02}"
    return f"{text},{ms % 1000:03}" if comma else text[3:]


def main():
    brand()
    social_preview()
    diagrams()
    with tempfile.TemporaryDirectory() as temp:
        temp = Path(temp).resolve()
        r = story(Demo(temp))
        screenshots(r)
        e = everyday(Demo(temp / "everyday"))
        cli_stills(e)
        print(f"gif: {gif(e):.1f} s")


if __name__ == "__main__":
    main()
