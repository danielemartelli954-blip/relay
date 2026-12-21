"""Browser bridge: the native messaging host the Relay browser extension talks to.

Why native messaging and not a localhost port: the browser starts this host only for the extension ids listed in
its manifest, the conversation runs over the host's stdin/stdout, and no port is opened that a web page (or another
computer) could reach. The host also checks the caller's origin itself, and accepts only explicit user actions:
'capture' (the user clicked Send to Relay after a preview) and 'attach' (send a review back to a package).

Message framing (Chrome, Edge, Brave, Firefox): 4-byte native-endian length, then UTF-8 JSON.
"""
from __future__ import annotations

import json
import struct
import sys
from pathlib import Path

from ..models import now
from ..services import trusted
from .store import WorkStore, build, home

HOST_NAME = "dev.relay.work"
MAX_MESSAGE = 512_000
BROWSERS = {
    "chrome": (r"Software\Google\Chrome\NativeMessagingHosts", "~/Library/Application Support/Google/Chrome/NativeMessagingHosts",
               "~/.config/google-chrome/NativeMessagingHosts"),
    "edge": (r"Software\Microsoft\Edge\NativeMessagingHosts", "~/Library/Application Support/Microsoft Edge/NativeMessagingHosts",
             "~/.config/microsoft-edge/NativeMessagingHosts"),
    "brave": (r"Software\BraveSoftware\Brave-Browser\NativeMessagingHosts",
              "~/Library/Application Support/BraveSoftware/Brave-Browser/NativeMessagingHosts",
              "~/.config/BraveSoftware/Brave-Browser/NativeMessagingHosts"),
    "chromium": (r"Software\Chromium\NativeMessagingHosts", "~/Library/Application Support/Chromium/NativeMessagingHosts",
                 "~/.config/chromium/NativeMessagingHosts"),
}


def state_file() -> Path:
    return home() / "bridge.json"


def state() -> dict:
    try:
        return json.loads(state_file().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def paired() -> bool:
    return bool(state().get("extension_ids"))


def _save_state(data: dict) -> None:
    from ..engine import atomic_write
    state_file().parent.mkdir(parents=True, exist_ok=True)
    atomic_write(state_file(), json.dumps(data, indent=1))


# ---------------------------------------------------------------- installing


def install(extension_id: str, browser: str = "chrome", python: str | None = None) -> dict:
    """Write the host launcher and manifest, and register them for `browser`. Returns what was written. The
    registration is per user (HKCU on Windows, the user's browser folder elsewhere): no administrator rights."""
    import re
    if not re.fullmatch(r"[a-p]{32}", extension_id):
        raise ValueError("an extension id is 32 letters a-p (see chrome://extensions with Developer mode on)")
    if browser not in BROWSERS:
        raise ValueError(f"browser is one of {', '.join(BROWSERS)}")
    folder = home() / "bridge"
    folder.mkdir(parents=True, exist_ok=True)
    exe = python or sys.executable
    if sys.platform == "win32":
        launcher = folder / "relay-work-host.bat"
        launcher.write_text(f'@echo off\r\n"{exe}" -m relay.work.bridge %*\r\n', encoding="utf-8")
    else:
        launcher = folder / "relay-work-host.sh"
        launcher.write_text(f'#!/bin/sh\nexec "{exe}" -m relay.work.bridge "$@"\n', encoding="utf-8")
        launcher.chmod(0o755)
    current = state()
    ids = sorted({*current.get("extension_ids", []), extension_id})
    manifest = {"name": HOST_NAME, "description": "Relay Work Exchange bridge", "path": str(launcher),
                "type": "stdio", "allowed_origins": [f"chrome-extension://{i}/" for i in ids]}
    manifest_path = folder / f"{HOST_NAME}.json"
    manifest_path.write_text(json.dumps(manifest, indent=1), encoding="utf-8")
    registered = ""
    key, mac, linux = BROWSERS[browser]
    if sys.platform == "win32":
        import winreg
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, f"{key}\\{HOST_NAME}") as handle:
            winreg.SetValueEx(handle, "", 0, winreg.REG_SZ, str(manifest_path))
        registered = f"HKCU\\{key}\\{HOST_NAME}"
    else:
        target = Path(mac if sys.platform == "darwin" else linux).expanduser()
        target.mkdir(parents=True, exist_ok=True)
        (target / f"{HOST_NAME}.json").write_text(json.dumps(manifest, indent=1), encoding="utf-8")
        registered = str(target / f"{HOST_NAME}.json")
    _save_state({**current, "extension_ids": ids, "browsers": sorted({*current.get("browsers", []), browser}),
                 "installed_at": now().isoformat()})
    return {"manifest": str(manifest_path), "launcher": str(launcher), "registered": registered}


def uninstall() -> None:
    current = state()
    for browser in current.get("browsers", []):
        key, mac, linux = BROWSERS[browser]
        if sys.platform == "win32":
            import winreg
            try:
                winreg.DeleteKey(winreg.HKEY_CURRENT_USER, f"{key}\\{HOST_NAME}")
            except OSError:
                pass
        else:
            (Path(mac if sys.platform == "darwin" else linux).expanduser() / f"{HOST_NAME}.json").unlink(missing_ok=True)
    state_file().unlink(missing_ok=True)


# ---------------------------------------------------------------- handling messages


def _projects() -> list[dict]:
    return [{"name": Path(p).name, "path": p} for p in trusted() if Path(p).is_dir()][:50]


def handle(message: dict, store: WorkStore | None = None) -> dict:
    """One request from the extension. Every write here follows a click by the user in the extension's preview."""
    store = store or WorkStore()
    if not isinstance(message, dict):
        return {"ok": False, "error": "bad request"}
    kind = message.get("type")
    try:
        if kind == "ping":
            from .. import __version__
            return {"ok": True, "version": __version__, "host": HOST_NAME}
        if kind == "projects":
            return {"ok": True, "projects": _projects()}
        if kind == "recent":
            return {"ok": True, "packages": [{"id": p.short, "title": p.intent.title[:100], "status": p.status}
                                             for p in store.list(limit=15)]}
        if kind == "capture":
            p = message.get("payload") or {}
            text = str(p.get("text", ""))
            if not text.strip():
                return {"ok": False, "error": "nothing selected"}
            project = p.get("project") or None
            if project and project not in {x["path"] for x in _projects()}:
                return {"ok": False, "error": "unknown project: choose one set up with relay init on this computer"}
            pkg = build(title=(p.get("title") or None), text=text, goal=str(p.get("goal") or ""),
                        provider=str(p.get("provider") or "web"), capture_method="browser_extension",
                        created_by="extension", project=project, destination=p.get("destination") or None,
                        url=p.get("url") or None, conversation_title=p.get("conversation_title") or None,
                        prompt=p.get("prompt") or None, application=str(p.get("application") or ""))
            pkg, duplicate = store.create(pkg, actor="extension")
            if p.get("approve") and not duplicate:  # the user ticked "ready to work on" in the preview
                pkg = store.approve(pkg.package_id, by="user", via="browser_extension", note="confirmed in the extension")
                if pkg.execution.preferred_provider:
                    pkg = store.route(pkg.package_id, pkg.execution.preferred_provider, actor="user",
                                      via="browser_extension", approve=False)
            return {"ok": True, "id": pkg.short, "package_id": pkg.package_id, "duplicate": duplicate,
                    "status": pkg.status}
        if kind == "attach":
            text = str(message.get("text", ""))
            note_kind = message.get("kind") if message.get("kind") in ("review", "note") else "review"
            pkg = store.note(str(message.get("package", "")), text, kind=note_kind, author="extension", trust="untrusted")
            return {"ok": True, "id": pkg.short, "status": pkg.status}
        return {"ok": False, "error": f"unknown request {kind!r}"}
    except ValueError as error:
        return {"ok": False, "error": str(error)}


def read_message(stream) -> dict | None:
    raw = stream.read(4)
    if len(raw) < 4:
        return None
    size = struct.unpack("=I", raw)[0]
    if size > MAX_MESSAGE:
        left = size
        while left > 0:  # skip it in small pieces, never holding it in memory
            chunk = stream.read(min(left, 65536))
            if not chunk:
                return None
            left -= len(chunk)
        return {"type": "_too_large"}
    try:
        return json.loads(stream.read(size).decode("utf-8"))
    except ValueError:
        return {"type": "_invalid"}


def write_message(stream, data: dict) -> None:
    body = json.dumps(data, ensure_ascii=False).encode("utf-8")
    stream.write(struct.pack("=I", len(body)))
    stream.write(body)
    stream.flush()


def serve(argv: list[str] | None = None, stdin=None, stdout=None) -> int:
    """The host loop. The browser passes the caller's origin as the first argument: it must be a paired extension."""
    argv = sys.argv[1:] if argv is None else argv
    stdin = stdin or sys.stdin.buffer
    stdout = stdout or sys.stdout.buffer
    origin = next((a for a in argv if a.startswith("chrome-extension://") or a.startswith("moz-extension://")), "")
    allowed = {f"chrome-extension://{i}/" for i in state().get("extension_ids", [])}
    if origin not in allowed:
        write_message(stdout, {"ok": False, "error": "this extension is not paired with Relay: run relay work bridge install"})
        return 1
    store = WorkStore()
    while True:
        message = read_message(stdin)
        if message is None:
            return 0
        if message.get("type") == "_too_large":
            write_message(stdout, {"ok": False, "error": "message too large (limit 500 kB)"})
            continue
        write_message(stdout, handle(message, store))


if __name__ == "__main__":
    raise SystemExit(serve())
