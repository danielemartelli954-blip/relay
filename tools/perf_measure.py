"""Measure Relay on real projects, on this machine. Prints a Markdown table; numbers are never edited by hand.

    python tools/perf_measure.py [project folder ...]

With no argument it measures a copy of this repository and a copy of Python's own standard library (thousands
of real files), with and without git. Each project is copied to a temporary folder first: the original is never
touched. Every step runs `python -m relay.cli` in a new process, as a user or a hook would, sampled with psutil
for peak memory and CPU time. The dashboard is started on a free port and its API timed over HTTP.
"""
from __future__ import annotations

import http.cookiejar
import os
import platform
import re
import shutil
import statistics
import subprocess
import sys
import sysconfig
import tempfile
import time
import urllib.request
from pathlib import Path

import psutil

ROOT = Path(__file__).resolve().parents[1]
ENV = dict(os.environ, PYTHONPATH=str(ROOT / "src"), PYTHONIOENCODING="utf-8")
IGNORE = shutil.ignore_patterns(".git", ".relay", "__pycache__", "*.pyc", ".venv", "venv", "node_modules", ".pytest_cache",
                                "site-packages")


def measure(args: list[str], cwd: Path) -> dict:
    """Wall time, peak memory and CPU time of one relay process."""
    began = time.perf_counter()
    proc = psutil.Popen([sys.executable, "-m", "relay.cli", *args], cwd=cwd, env=ENV,
                        stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    peak, cpu = 0, {}
    while proc.poll() is None:
        # A virtual environment's python.exe on Windows is a launcher: the real interpreter is its child.
        try:
            family = [proc, *proc.children(recursive=True)]
        except psutil.Error:
            family = [proc]
        for p in family:
            try:
                info = p.memory_info()
                peak = max(peak, getattr(info, "peak_wset", 0) or info.rss)
                times = p.cpu_times()
                cpu[p.pid] = times.user + times.system
            except psutil.Error:
                pass
        time.sleep(0.01)
    cpu = sum(cpu.values())
    out = proc.stdout.read().decode("utf-8", "replace")
    if proc.returncode not in (0, 1):
        raise RuntimeError(f"relay {' '.join(args)} failed: {out[-400:]}")
    return {"seconds": time.perf_counter() - began, "peak_mb": peak / 2**20, "cpu_s": cpu, "out": out}


def copy(source: Path, target: Path, git: bool) -> Path:
    shutil.copytree(source, target, ignore=IGNORE)
    if git and shutil.which("git"):
        for args in (["init", "-q"], ["add", "-A"], ["-c", "user.name=perf", "-c", "user.email=perf@example.invalid",
                                                    "commit", "-q", "-m", "copy"]):
            subprocess.run(["git", *args], cwd=target, capture_output=True)
    return target


def dashboard(cwd: Path, trials: int = 10) -> dict:
    proc = subprocess.Popen([sys.executable, "-m", "relay.cli", "dashboard", "--port", "0", "--no-browser", "--readonly"],
                            cwd=cwd, env=ENV, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8")
    try:
        url, deadline = None, time.time() + 60
        while time.time() < deadline and url is None:
            found = re.search(r"http://127\.0\.0\.1:\d+/\?token=\S+", proc.stdout.readline())
            url = found.group(0) if found else None
        if url is None:
            return {}
        opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
        opener.open(url, timeout=30).read()
        base, out = url.split("/?")[0], {}
        for path in ("/api/overview", "/api/timeline", "/api/system"):
            times = []
            for _ in range(trials):
                began = time.perf_counter()
                opener.open(base + path, timeout=60).read()
                times.append(time.perf_counter() - began)
            out[path] = statistics.median(times)
        family = [psutil.Process(proc.pid), *psutil.Process(proc.pid).children(recursive=True)]
        for p in family:
            p.cpu_percent(None)
        time.sleep(3)
        out["idle_cpu_percent"] = sum(p.cpu_percent(None) for p in family)
        out["idle_mb"] = max(p.memory_info().rss for p in family) / 2**20
        return out
    finally:
        proc.terminate()
        proc.wait(timeout=30)


def project_report(source: Path, name: str, target: Path, git: bool) -> list[str]:
    root = copy(source, target, git)
    files = sum(1 for p in root.rglob("*") if p.is_file() and ".git" not in p.parts)
    init = measure(["init"], root)
    same = measure(["update"], root)
    edited = next(p for p in sorted(root.rglob("*.py")) if ".git" not in p.parts)
    edited.write_text(edited.read_text(encoding="utf-8", errors="replace") + "\n# perf\n", encoding="utf-8")
    one = measure(["update"], root)
    brief = measure(["brief"], root)
    context = measure(["context"], root)
    state = root / ".relay" / "state.db"
    label = f"{name}, {'git' if git else 'no git'}, {files} files"
    rows = [f"| {label} | `relay init` | {init['seconds']:.2f} s | {init['peak_mb']:.0f} MB | {init['cpu_s']:.2f} s |",
            f"| {label} | `relay update`, nothing changed | {same['seconds']:.2f} s | {same['peak_mb']:.0f} MB | {same['cpu_s']:.2f} s |",
            f"| {label} | `relay update`, one file changed | {one['seconds']:.2f} s | {one['peak_mb']:.0f} MB | {one['cpu_s']:.2f} s |",
            f"| {label} | `relay brief` ({len(brief['out'])} characters) | {brief['seconds']:.2f} s | {brief['peak_mb']:.0f} MB | "
            f"{brief['cpu_s']:.2f} s |",
            f"| {label} | `relay context` | {context['seconds']:.2f} s | {context['peak_mb']:.0f} MB | {context['cpu_s']:.2f} s |",
            f"| {label} | state.db size | {state.stat().st_size / 1024:.0f} KB | | |"]
    board = dashboard(root)
    for path in ("/api/overview", "/api/timeline", "/api/system"):
        if path in board:
            rows.append(f"| {label} | dashboard `{path}`, median of 10 | {board[path] * 1000:.0f} ms | | |")
    if board:
        rows.append(f"| {label} | dashboard idle, 3 s | {board['idle_cpu_percent']:.1f}% CPU | {board['idle_mb']:.0f} MB | |")
    return rows


def main() -> None:
    stdlib = Path(sysconfig.get_path("stdlib"))
    sources = [(Path(a).resolve(), Path(a).resolve().name, True) for a in sys.argv[1:]] or [
        (ROOT, "relay repository", True), (stdlib, "Python standard library", True), (stdlib, "Python standard library", False)]
    start = [measure(["--version"], Path.cwd()) for _ in range(5)]
    lines = ["| Project | Step | Time | Peak memory | CPU time |", "|---|---|---|---|---|",
             f"| none | start-up only (`relay --version`, median of 5) | {statistics.median(s['seconds'] for s in start):.2f} s | "
             f"{statistics.median(s['peak_mb'] for s in start):.0f} MB | |"]
    base = Path(tempfile.mkdtemp(prefix="relay-perf-"))
    try:
        for i, (source, name, git) in enumerate(sources):
            lines += project_report(source, name, base / str(i), git)
    finally:
        shutil.rmtree(base, ignore_errors=True)
    print(f"Python {platform.python_version()}, {platform.system()} {platform.release()}, {psutil.cpu_count()} logical CPUs, "
          f"{psutil.virtual_memory().total / 2**30:.0f} GB RAM\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
