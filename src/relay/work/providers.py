"""Provider adapters: what each AI tool can really do with a Work Package, checked on this computer.

Every adapter declares its integration methods with an honest status. "connected" is used only when a two-way
channel is configured (an MCP client set up to start `relay mcp`); a CLI that is installed but not wired is
"available"; a chat website reachable only through copy or the browser extension is "manual" or "extension".
Nothing here pretends to call a provider's private API. Detection reads PATH and small config files only.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import webbrowser
from dataclasses import dataclass, field
from pathlib import Path

INTEGRATION_KINDS = ("native", "official_api", "mcp", "a2a", "browser_extension", "cli", "file", "manual",
                     "unsupported")


@dataclass
class Method:
    kind: str           # one of INTEGRATION_KINDS
    status: str         # connected | available | not_configured | not_installed | extension | manual | unsupported
    detail: str = ""

    def as_dict(self) -> dict:
        return {"kind": self.kind, "status": self.status, "detail": self.detail}


@dataclass
class Provider:
    id: str
    name: str
    category: str                     # reasoning | execution | hybrid
    capabilities: list[str]           # what Relay can do with it today
    good_for: list[str]               # task types, for the deterministic router
    binary: str | None = None
    site: str | None = None
    launch: list[str] | None = None   # interactive command; the prompt is appended
    mcp_config: list[str] = field(default_factory=list)  # files where an MCP client lists its servers
    notes: str = ""

    # ------------------------------------------------------------ detection

    def installed(self) -> str | None:
        return shutil.which(self.binary) if self.binary else None

    def mcp_configured(self) -> bool:
        for name in self.mcp_config:
            path = Path(os.path.expanduser(name))
            try:
                if not path.is_file() or path.stat().st_size > 20_000_000:
                    continue
                text = path.read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
            if path.suffix == ".toml":
                if "[mcp_servers.relay]" in text or '[mcp_servers."relay"]' in text:
                    return True
                continue
            try:
                data = json.loads(text)
            except ValueError:
                continue
            if _has_relay_server(data):
                return True
        return False

    def methods(self, bridge_paired: bool = False) -> list[Method]:
        out: list[Method] = []
        if self.category in ("execution", "hybrid"):
            where = self.installed()
            if self.mcp_config:
                if self.mcp_configured():
                    out.append(Method("mcp", "connected" if where or not self.binary else "not_installed",
                                      "relay mcp is registered in its MCP settings"))
                else:
                    out.append(Method("mcp", "not_configured", f"run: relay work connect {self.id}"))
            if self.binary:
                out.append(Method("cli", "available" if where else "not_installed",
                                  where or f"'{self.binary}' is not on PATH"))
            out.append(Method("file", "available", "relay work show/result from its terminal"))
        if self.site:
            out.append(Method("browser_extension", "extension" if bridge_paired else "not_configured",
                              "Send to Relay from the page" if bridge_paired else "install the Relay extension "
                              "(extension/README.md) and run relay work bridge install"))
            out.append(Method("manual", "manual", "copy a brief or a review request, paste the answer back"))
        return out

    def status(self, bridge_paired: bool = False) -> str:
        """One word for lists: the best method that works."""
        found = {m.kind: m.status for m in self.methods(bridge_paired)}
        if found.get("mcp") == "connected":
            return "connected"
        if found.get("cli") == "available":
            return "available"
        if self.site:
            return "extension" if bridge_paired else "manual"
        if self.id == "human":
            return "available"
        # The file fallback (relay work show/result from its terminal) always works but is not a connection.
        return "not_installed" if self.binary else "not_configured"

    def describe(self, bridge_paired: bool = False) -> dict:
        return {"id": self.id, "name": self.name, "category": self.category, "status": self.status(bridge_paired),
                "capabilities": self.capabilities, "good_for": self.good_for,
                "methods": [m.as_dict() for m in self.methods(bridge_paired)], "notes": self.notes}


def _has_relay_server(data) -> bool:
    """True if a JSON MCP config (Claude Code, Gemini CLI, Cursor, Windsurf) lists a server running `relay mcp`."""
    if isinstance(data, dict):
        servers = data.get("mcpServers")
        if isinstance(servers, dict):
            for name, spec in servers.items():
                if name == "relay" or (isinstance(spec, dict) and "mcp" in (spec.get("args") or [])
                                       and "relay" in str(spec.get("command", ""))):
                    return True
        return any(_has_relay_server(v) for v in data.values() if isinstance(v, dict | list))
    if isinstance(data, list):
        return any(_has_relay_server(v) for v in data)
    return False


EXEC_CAPS = ["receive_work", "return_results", "read_project_context", "status_updates", "approval_gate"]
CHAT_CAPS = ["send_work_to_relay", "review_results"]

PROVIDERS: dict[str, Provider] = {p.id: p for p in [
    Provider("claude_code", "Claude Code", "execution", EXEC_CAPS, ["development", "review", "documentation", "analysis"],
             binary="claude", launch=["claude"], mcp_config=["~/.claude.json", ".mcp.json"],
             notes="Uses its own session, tools and permission prompts. Relay skill: /relay work."),
    Provider("codex", "OpenAI Codex", "execution", EXEC_CAPS, ["development", "review"],
             binary="codex", launch=["codex"], mcp_config=["~/.codex/config.toml"],
             notes="MCP via ~/.codex/config.toml. Deeper control (Codex App Server, JSON-RPC) is not used by Relay yet."),
    Provider("gemini_cli", "Gemini CLI", "execution", EXEC_CAPS, ["development", "research", "analysis"],
             binary="gemini", launch=["gemini", "-i"], mcp_config=["~/.gemini/settings.json"]),
    Provider("cursor", "Cursor", "execution", ["receive_work", "return_results", "read_project_context"],
             ["development"], mcp_config=["~/.cursor/mcp.json"], notes="Through MCP only; Relay cannot open Cursor itself."),
    Provider("windsurf", "Windsurf", "execution", ["receive_work", "return_results", "read_project_context"],
             ["development"], mcp_config=["~/.codeium/windsurf/mcp_config.json"], notes="Through MCP only."),
    Provider("chatgpt", "ChatGPT", "reasoning", CHAT_CAPS, ["design", "research", "question", "review", "analysis"],
             site="https://chatgpt.com/",
             notes="Custom MCP connectors in ChatGPT depend on plan and workspace settings (documented for Business/"
                   "Enterprise/Edu as of Dec 2026) and need a public HTTPS server: Relay does not expose one. Use the "
                   "browser extension or copy and paste."),
    Provider("claude_web", "Claude (web/desktop)", "reasoning", CHAT_CAPS, ["design", "research", "question", "review"],
             site="https://claude.ai/new"),
    Provider("gemini", "Gemini (web)", "reasoning", CHAT_CAPS, ["research", "analysis", "question"],
             site="https://gemini.google.com/app"),
    Provider("perplexity", "Perplexity", "reasoning", CHAT_CAPS, ["research", "question"],
             site="https://www.perplexity.ai/"),
    Provider("human", "A person", "hybrid", ["receive_work", "return_results"], ["other"],
             notes="Export the package and send the file; import the answer."),
]}

ALIASES = {"claude": "claude_code", "claude-code": "claude_code", "claudecode": "claude_code", "openai_codex": "codex",
           "gpt": "chatgpt", "openai": "chatgpt", "gemini-cli": "gemini_cli", "gemini_web": "gemini",
           "claude.ai": "claude_web", "claudeai": "claude_web", "pplx": "perplexity", "user": "human"}


def get_provider(name: str) -> Provider:
    key = (name or "").strip().lower().replace("-", "_").replace(" ", "_")
    key = ALIASES.get(key, ALIASES.get(name.strip().lower(), key))
    if key not in PROVIDERS:
        raise ValueError(f"unknown provider {name!r}: use one of {', '.join(PROVIDERS)}")
    return PROVIDERS[key]


def bridge_paired() -> bool:
    from .bridge import paired
    return paired()


def all_providers() -> list[dict]:
    paired = bridge_paired()
    return [p.describe(paired) for p in PROVIDERS.values()]


# ---------------------------------------------------------------- routing


def settings_file() -> Path:
    from .store import home
    return home() / "settings.json"


def preferences() -> dict:
    try:
        return json.loads(settings_file().read_text(encoding="utf-8")).get("prefer", {})
    except (OSError, ValueError, AttributeError):
        return {}


def suggest(pkg) -> list[dict]:
    """Providers for this package, best first, with the reason. Deterministic: task type, what is installed and
    connected, the user's stated preference. The user always chooses; this only orders the list."""
    paired = bridge_paired()
    prefer = preferences().get(pkg.intent.task_type)
    rank = {"connected": 0, "available": 1, "extension": 2, "manual": 3, "not_installed": 9}
    out = []
    for p in PROVIDERS.values():
        if p.id == "human":
            continue
        status = p.status(paired)
        fits = pkg.intent.task_type in p.good_for
        score = rank.get(status, 9) + (0 if fits else 5) - (10 if p.id == prefer else 0) \
            - (10 if p.id == pkg.execution.preferred_provider else 0)
        if pkg.execution.execution_mode == "local" and pkg.intent.task_type == "development" and p.category == "reasoning":
            score += 3
        why = [w for w in (f"good for {pkg.intent.task_type}" if fits else "", status.replace("_", " "),
                           "your preference" if p.id == prefer else "",
                           "asked for in the package" if p.id == pkg.execution.preferred_provider else "") if w]
        out.append({"provider": p.id, "name": p.name, "status": status, "score": score, "why": ", ".join(why)})
    return sorted(out, key=lambda r: r["score"])


# ---------------------------------------------------------------- opening a package in a tool


def copy_to_clipboard(text: str) -> bool:
    commands = ([["clip"]] if sys.platform == "win32" else [["pbcopy"]] if sys.platform == "darwin"
                else [["wl-copy"], ["xclip", "-selection", "clipboard"], ["xsel", "--clipboard", "--input"]])
    for cmd in commands:
        if shutil.which(cmd[0]):
            try:
                data = text.encode("utf-16-le") if cmd[0] == "clip" else text.encode()
                subprocess.run(cmd, input=data, check=True, timeout=5)
                return True
            except (OSError, subprocess.SubprocessError):
                continue
    return False


def launch(provider: Provider, prompt: str, cwd: Path | None) -> str:
    """Open the tool for the user with the prompt, in a new terminal window (CLI agents) or the browser (chat sites).
    Only when the user asked for it (--launch). Returns what was done."""
    if provider.launch and provider.installed():
        cmd = [*provider.launch, prompt]
        folder = str(cwd) if cwd and cwd.is_dir() else None
        if sys.platform == "win32":
            subprocess.Popen(["cmd", "/c", "start", f"Relay - {provider.name}", "cmd", "/k", *cmd], cwd=folder)
        elif sys.platform == "darwin":
            script = " ".join(_quote(c) for c in cmd)
            subprocess.Popen(["osascript", "-e", f'tell application "Terminal" to do script "cd {_quote(folder or ".")} && {script}"'])
        else:
            term = shutil.which("x-terminal-emulator") or shutil.which("gnome-terminal") or shutil.which("konsole")
            if not term:
                return "no terminal emulator found: run the command printed above yourself"
            subprocess.Popen([term, "--", *cmd], cwd=folder)
        return f"opened {provider.name} in a new terminal" + (f" in {folder}" if folder else "")
    if provider.site:
        webbrowser.open(provider.site)
        return f"opened {provider.site}: paste with Ctrl+V"
    return f"{provider.name} cannot be opened by Relay: use the prompt above"


def _quote(text: str) -> str:
    return "'" + text.replace("'", "'\\''") + "'"


# ---------------------------------------------------------------- connecting an MCP client


def connect_command(provider: Provider) -> list[str] | None:
    """The provider's own command that registers `relay mcp`, when it has one. Relay never edits another tool's
    configuration file by itself."""
    if provider.id == "claude_code":
        return ["claude", "mcp", "add", "--scope", "user", "relay", "--", "relay", "mcp"]
    if provider.id == "codex":
        return ["codex", "mcp", "add", "relay", "--", "relay", "mcp"]
    if provider.id == "gemini_cli":
        return ["gemini", "mcp", "add", "relay", "relay", "mcp"]
    return None


CONNECT_SNIPPETS = {
    "cursor": ('~/.cursor/mcp.json', '{ "mcpServers": { "relay": { "command": "relay", "args": ["mcp"] } } }'),
    "windsurf": ('~/.codeium/windsurf/mcp_config.json', '{ "mcpServers": { "relay": { "command": "relay", "args": ["mcp"] } } }'),
    "codex": ('~/.codex/config.toml', '[mcp_servers.relay]\ncommand = "relay"\nargs = ["mcp"]'),
}
