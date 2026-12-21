"""Retake the dashboard screenshots in assets/screenshots from a real demo project, in dark and light.

Needs an installed `relay` (or RELAY_BIN=path to it), Pillow, git, and Chrome, Chromium or Edge.
Run: python tools/make_screens.py
Everything runs in a temporary folder with its own RELAY_HOME and RELAY_COMPANION_HOME, so your own projects,
work packages and companion settings are never read or shown. Each page is checked for private paths before
its picture is kept, and the PNGs are re-encoded without metadata.
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "assets" / "screenshots"
RELAY = os.environ.get("RELAY_BIN") or shutil.which("relay") or "relay"
BROWSERS = ["chrome", "google-chrome", "chromium", "chromium-browser", "msedge",
            r"C:\Program Files\Google\Chrome\Application\chrome.exe",
            r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
            "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"]
SHOTS = [  # (route, theme, file name)
    ("overview", "dark", "dashboard-overview-dark"), ("overview", "light", "dashboard-overview-light"),
    ("work", "dark", "dashboard-work-dark"), ("work", "light", "dashboard-work-light"),
    ("companion", "dark", "dashboard-companion-dark"), ("companion", "light", "dashboard-companion-light"),
    ("inbox", "dark", "dashboard-inbox-dark"), ("tasks", "dark", "dashboard-tasks-dark"),
    ("handoffs", "dark", "dashboard-handoffs-dark"), ("memory", "dark", "dashboard-memory-dark"),
    ("knowledge", "dark", "dashboard-knowledge-dark"), ("insights", "dark", "dashboard-insights-dark"),
    ("mesh", "dark", "dashboard-mesh-dark"), ("lessons", "light", "dashboard-lessons-light"),
    ("replay", "light", "dashboard-replay-light"), ("context", "light", "dashboard-context-light"),
    ("system", "light", "dashboard-system-light"),
]
CART = "PRICES = {'tea': 300, 'cake': 450}\n\n\ndef total(items):\n    return sum(PRICES[i] for i in items)\n"
AGENT = r'''
import pathlib
from relay.work.mcp import Server
from relay.work.store import WorkStore
store = WorkStore()
pkg = next(p for p in store.list() if p.intent.title.startswith("Review the discount"))
store.approve(pkg.short, by="person", via="dashboard")  # what the dashboard's Approve button records
server = Server(store)
server.call("relay_start_work_package", {"package_id": pkg.short, "provider": "claude_code", "agent": "claude-code"})
pathlib.Path("shop/discount.py").write_text("def discount(total):\n    # whole cents, rounded down\n    return total * 9 // 10\n")
server.call("relay_submit_result", {"package_id": pkg.short, "provider": "claude_code", "status": "completed",
    "summary": "discount() is right for whole cents; added a comment. No bug found.",
    "files_changed": ["shop/discount.py"], "tests_skipped": ["no tests exist for discount() yet"]})
from relay.dashboard.api import project_id
print(project_id(str(pathlib.Path(".").resolve())))
'''


def browser():
    for c in BROWSERS:
        found = shutil.which(c) or (c if Path(c).is_file() else None)
        if found:
            return found
    sys.exit("Chrome, Chromium or Edge is needed")


def relay_python():
    """The Python that runs `relay`, for the few steps an agent does over MCP."""
    if os.environ.get("RELAY_PYTHON"):
        return os.environ["RELAY_PYTHON"]
    folder = Path(shutil.which(RELAY) or RELAY).resolve().parent
    for name in ("python.exe", "python"):
        if (folder / name).is_file():
            return str(folder / name)
    return sys.executable


class Demo:
    def __init__(self, root: Path):
        self.root = root
        self.work = root / "bookshop"
        (self.work / "shop").mkdir(parents=True)
        (self.work / "shop" / "cart.py").write_text(CART, encoding="utf-8")
        (self.work / "README.md").write_text("# Bookshop\nA tiny shop used to show Relay.\n", encoding="utf-8")
        self.env = {**os.environ, "RELAY_HOME": str(root / "home"), "RELAY_COMPANION_HOME": str(root / "companion"),
                    "PYTHONIOENCODING": "utf-8", "NO_COLOR": "1", "COLUMNS": "120"}
        self.env["PATH"] = str(Path(shutil.which(RELAY) or RELAY).resolve().parent) + os.pathsep + self.env.get("PATH", "")
        subprocess.run(["git", "init", "-q"], cwd=self.work, check=True)

    def run(self, *args):
        done = subprocess.run([RELAY, *args], cwd=self.work, env=self.env, capture_output=True, text=True,
                              encoding="utf-8", stdin=subprocess.DEVNULL)
        if done.returncode:
            raise SystemExit(f"relay {' '.join(args)} failed:\n{done.stdout}\n{done.stderr}")
        return done.stdout

    def fill(self) -> str:
        r = self.run
        r("init")
        r("task", "Handle unknown items in total()", "--priority", "high", "--file", "shop/cart.py")
        r("task", "Add a receipt footer")
        r("decision", "Prices in cents", "--reason", "no float rounding errors", "--at", "shop/cart.py:1")
        r("fact", "total() raises KeyError for unknown items", "--file", "shop/cart.py")
        r("attempt", "Return 0 for unknown items", "--lesson", "it hid real typos in item names", "--file", "shop/cart.py")
        r("save", "Cart totals work", "--next", "Make total() skip unknown items")
        cart = self.work / "shop" / "cart.py"
        cart.write_text(cart.read_text(encoding="utf-8").replace("450", "480"), encoding="utf-8")
        (self.work / "shop" / "discount.py").write_text("def discount(total):\n    return total * 9 // 10\n", encoding="utf-8")
        r("save", "Discount module added, not wired in yet")
        r("checkpoint", "Unknown items still crash total(); receipt footer next")
        r("share", "--summary", "Tiny shop. Unknown items still crash total().")
        # Work Exchange: real packages through the real CLI ...
        spec = ("Add a CSV export of orders\n\nRequirements:\n- one row per order\n- totals in cents\n\n"
                "Acceptance criteria:\n- a test covers an empty order list\n")
        r("work", "create", "Add a CSV export of orders", "--goal", "Orders can be exported as CSV", "--from", "chatgpt",
          "--text", spec, "--project", ".", "--type", "development", "--to", "claude_code")
        r("work", "create", "Review the discount module", "--goal", "Find bugs before it is wired in", "--project", ".",
          "--type", "review", "--file", "shop/discount.py", "--to", "claude_code")
        r("work", "create", "Explain why totals are in cents", "--goal", "A short note for a new contributor",
          "--project", ".", "--type", "question", "--to", "codex")
        # ... then one approved by a person and done by an agent over the real MCP tools.
        done = subprocess.run([relay_python(), "-c", AGENT], cwd=self.work, env=self.env, capture_output=True,
                              text=True, encoding="utf-8")
        if done.returncode:
            raise SystemExit(f"agent round failed:\n{done.stdout}\n{done.stderr}")
        return done.stdout.strip().splitlines()[-1]


def main():
    chrome = browser()
    OUT.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as temp:
        demo = Demo(Path(temp).resolve())
        pid = demo.fill()
        marks = {"the demo folder": [str(demo.root), demo.root.as_posix()],
                 "your home folder": [str(Path.home()), Path.home().as_posix()], "your user name": [Path.home().name]}
        server = subprocess.Popen([RELAY, "dashboard", "--port", "0", "--no-browser", "--readonly"], cwd=demo.work,
                                  env=demo.env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                                  encoding="utf-8")
        try:
            url, deadline = None, time.time() + 30
            while time.time() < deadline and not url:
                m = re.search(r"(http://127\.0\.0\.1:\d+/\?token=[\w-]+)", server.stdout.readline() or "")
                url = m.group(1) if m else None
            if not url:
                raise SystemExit("the dashboard did not print its address")
            common = [chrome, "--headless=new", "--disable-gpu", "--no-first-run", "--hide-scrollbars",
                      f"--user-data-dir={demo.root / 'profile'}", "--window-size=1280,800",
                      "--virtual-time-budget=6000", "--force-device-scale-factor=1"]
            for route, theme, name in SHOTS:
                page = f"{url}#/{route}?project={pid}&theme={theme}"
                dom = subprocess.run(common + ["--dump-dom", page], capture_output=True, text=True, encoding="utf-8",
                                     timeout=90).stdout
                if "This page could not be shown" in dom:
                    raise SystemExit(f"{route}: the page could not be shown")
                leaked = [kind for kind, values in marks.items() if any(v and v in dom for v in values)]
                if leaked:
                    raise SystemExit(f"{route}: the page shows {', '.join(leaked)}; nothing saved for it")
                raw = demo.root / f"{name}.png"
                subprocess.run(common + [f"--screenshot={raw}", page], capture_output=True, timeout=90, check=True)
                with Image.open(raw) as image:  # a fresh image: no text chunks, no metadata
                    clean = Image.new("RGB", image.size)
                    clean.paste(image.convert("RGB"))
                    clean.save(OUT / f"{name}.png", optimize=True)
                print(f"{name}.png")
        finally:
            server.terminate()
            server.wait(timeout=10)


if __name__ == "__main__":
    main()
