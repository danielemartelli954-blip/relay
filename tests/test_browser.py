"""The pages in a real browser: headless Chrome or Chromium renders each route from real API data.
Skipped when no such browser is installed."""
import shutil
import subprocess
from pathlib import Path

import pytest
import test_dashboard as base

from relay.dashboard.api import project_id

project, run, start = base.project, base.run, base.start

CANDIDATES = ["chrome", "google-chrome", "chromium", "chromium-browser", "msedge",
              r"C:\Program Files\Google\Chrome\Application\chrome.exe",
              r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
              "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"]
BROWSER = next((found for c in CANDIDATES if (found := shutil.which(c) or (c if Path(c).is_file() else None))), None)

ROUTES = {
    "overview": ["Where things stand", "How Relay works", "Needs your attention"],
    "inbox": ["Needs attention", "nobody has checked it"],
    "projects": ["Projects", "shop"],
    "sessions": ["Sessions", "No session has registered"],
    "guide": ["Guide", "Work beside other sessions", "done in this project"],
    "memory": ["Memory", "totals are in cents"],
    "tasks": ["Tasks", "Round the totals"],
    "decisions": ["Decisions", "Keep cents"],
    "lessons": ["Lessons and checkpoints", "Use floats"],
    "knowledge": ["Knowledge graph", "cart.py"],
    "insights": ["Insights", "shop"],
    "mesh": ["Mesh", "No mesh found"],
    "replay": ["Replay", "of"],
    "timeline": ["Activity"],
    "handoffs": ["Hand over", "Received"],
    "context": ["What the agent reads"],
    "system": ["System", "Doctor"],
    "work": ["Work between AI tools", "No work packages here", "Nothing here is sample data"],
    "companion": ["Companion", "Relay works the same without it"],
}


@pytest.mark.skipif(not BROWSER, reason="no Chrome, Chromium or Edge installed")
def test_every_page_renders_real_data_in_a_browser(project, tmp_path):
    run("task", "Round the totals", "--file", "cart.py")
    run("decision", "Keep cents", "--reason", "no float drift", "--at", "cart.py:1")
    run("attempt", "Use floats", "--file", "cart.py")
    server = start()
    pid = project_id(str(project.resolve()))
    port = server.server_address[1]
    try:
        for route, expected in ROUTES.items():
            url = f"http://127.0.0.1:{port}/?token={server.token}#/{route}?project={pid}&theme=dark"
            dom = subprocess.run([BROWSER, "--headless=new", "--disable-gpu", "--no-first-run",
                                  f"--user-data-dir={tmp_path / 'profile'}", "--virtual-time-budget=5000", "--dump-dom", url],
                                 capture_output=True, text=True, encoding="utf-8", timeout=90).stdout
            assert "This page could not be shown" not in dom, route
            for text in expected:
                assert text in dom, (route, text)
            assert "<script>alert(1)</script>" not in dom  # the hostile fact stays text
    finally:
        server.shutdown()
