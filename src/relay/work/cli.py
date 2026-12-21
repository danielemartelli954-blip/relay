"""`relay work ...`: the Work Exchange from the terminal, and `relay mcp`.

Exit codes: 0 done, 1 error (message on stderr), 4 refused because a person must do it (approval from a terminal).
Every command that shows data has --json for scripts and agents.
"""
from __future__ import annotations

import functools
import json
import os
import subprocess
import sys
from pathlib import Path

import typer

from ..models import local
from . import brief, providers
from .context import resolve
from .schema import STATUSES, TASK_TYPES, schemas
from .store import WorkStore, age, build

app = typer.Typer(no_args_is_help=False, invoke_without_command=True,
                  help="Move work between AI tools: work packages in, results back (Relay Work Exchange).")
bridge_app = typer.Typer(no_args_is_help=True, help="The browser extension bridge (native messaging).")
app.add_typer(bridge_app, name="bridge")

ICON = {"incoming": "new", "ready": "ready", "in_progress": "working", "blocked": "BLOCKED",
        "review_needed": "REVIEW", "completed": "done", "failed": "FAILED"}


def _store() -> WorkStore:
    return WorkStore()


def human() -> bool:
    """An interactive terminal on both ends. A guard against approvals run automatically by a script or an agent's
    shell tool, not a security boundary: anything that can run commands as you can also edit the files."""
    if os.environ.get("RELAY_WORK_HUMAN") == "1":  # tests, and people driving Relay from their own scripts
        return True
    return sys.stdin.isatty() and sys.stdout.isatty()


def cmd(group=app, name: str | None = None):
    def wrap(fn):
        @functools.wraps(fn)
        def run(*args, **kwargs):
            try:
                return fn(*args, **kwargs)
            except PermissionError as error:
                typer.echo(f"relay: {error}", err=True)
                raise typer.Exit(4)
            except ValueError as error:
                typer.echo(f"relay: {error}", err=True)
                raise typer.Exit(1)
        return group.command(name)(run)
    return wrap


def _out(data) -> None:
    typer.echo(json.dumps(data, indent=1, ensure_ascii=False, default=str))


def _read_text(text: str | None, paste: bool, stdin: bool, file: str | None) -> str:
    if file:
        path = Path(file)
        if path.stat().st_size > 1_000_000:
            raise ValueError("that file is over 1 MB: reference it with --file-ref instead of capturing it")
        return path.read_text(encoding="utf-8", errors="replace")
    if stdin:
        return sys.stdin.read()
    if paste:
        return read_clipboard()
    return text or ""


def read_clipboard() -> str:
    commands = ([["powershell", "-NoProfile", "-Command", "Get-Clipboard -Raw"]] if sys.platform == "win32"
                else [["pbpaste"]] if sys.platform == "darwin" else [["wl-paste"], ["xclip", "-o", "-selection", "clipboard"]])
    for c in commands:
        try:
            out = subprocess.run(c, capture_output=True, timeout=10, encoding="utf-8", errors="replace")
            if out.returncode == 0:
                return out.stdout
        except (OSError, subprocess.SubprocessError):
            continue
    raise ValueError("could not read the clipboard: pipe the text in with --stdin instead")


def _row(p) -> str:
    who = p.lifecycle.assigned_provider or p.execution.preferred_provider or "-"
    proj = p.project.project_name or "-"
    res = f" · {len(p.results)} result{'s' if len(p.results) != 1 else ''}" if p.results else ""
    return f"{p.short}  {ICON[p.status]:<8} {p.intent.title[:60]:<60}  {p.source.provider} -> {who} · {proj} · {age(p.updated_at)}{res}"


# ---------------------------------------------------------------- overview


@app.callback()
def overview(ctx: typer.Context) -> None:
    """With no subcommand: what needs you, then everything open."""
    if ctx.invoked_subcommand:
        return
    store = _store()
    pkgs = store.list()
    if not pkgs:
        typer.echo("No work packages yet.\n  Capture one:  relay work create \"Title\" --goal \"...\"   "
                   "or copy an answer and run  relay work paste --from chatgpt")
        return
    attention = [p for p in pkgs if p.status in ("incoming", "review_needed", "blocked", "failed")]
    working = [p for p in pkgs if p.status == "in_progress"]
    if attention:
        typer.echo("Needs you:")
        for p in attention:
            hint = {"incoming": f"relay work open {p.short} --to <tool>", "review_needed": f"relay work show {p.short}",
                    "blocked": f"relay work show {p.short}", "failed": f"relay work show {p.short}"}[p.status]
            typer.echo(f"  {_row(p)}\n      next: {hint}")
    if working:
        typer.echo("Being worked on:")
        for p in working:
            typer.echo(f"  {_row(p)}")
    rest = [p for p in pkgs if p not in attention and p not in working and p.status != "completed"]
    if rest:
        typer.echo("Ready:")
        for p in rest:
            typer.echo(f"  {_row(p)}")
    done = sum(1 for p in pkgs if p.status == "completed")
    if done:
        typer.echo(f"{done} completed (relay work list --status completed)")


@cmd(name="list")
def list_(status: str = typer.Option(None, help=f"One of: {', '.join(STATUSES)}"),
          query: str = typer.Option("", "--query", "-q", help="Words in the title or goal"),
          provider: str = typer.Option(None, help="From or assigned to this provider"),
          all_: bool = typer.Option(False, "--all", help="Include archived"),
          as_json: bool = typer.Option(False, "--json")):
    """List work packages, newest first."""
    pkgs = _store().list(status=status, query=query, include_archived=all_,
                         provider=providers.get_provider(provider).id if provider else None)
    if as_json:
        return _out([{"id": p.short, "package_id": p.package_id, "title": p.intent.title, "goal": p.intent.goal,
                      "status": p.status, "from": p.source.provider, "assigned": p.lifecycle.assigned_provider,
                      "project": p.project.project_name, "results": len(p.results), "archived": p.archived,
                      "updated_at": p.updated_at.isoformat()} for p in pkgs])
    for p in pkgs:
        typer.echo(_row(p))
    if not pkgs:
        typer.echo("Nothing here.")


# ---------------------------------------------------------------- creating


def _create(pkg, ready: bool, as_json: bool) -> None:
    store = _store()
    pkg, duplicate = store.create(pkg, actor="user")
    if ready and not duplicate:
        if not human():
            typer.echo("relay: created, but only a person at a terminal can mark it ready (approval)", err=True)
        else:
            pkg = store.approve(pkg.package_id, by="user", via="cli")
    if as_json:
        return _out({"id": pkg.short, "package_id": pkg.package_id, "status": pkg.status, "duplicate": duplicate})
    typer.echo(f"{'Already in the inbox' if duplicate else 'Created'}: {pkg.short} \"{pkg.intent.title}\" ({pkg.status})")
    found = [f"{len(pkg.acceptance_criteria)} criteria" if pkg.acceptance_criteria else "",
             f"{len(pkg.requirements.functional)} requirements" if pkg.requirements.functional else "",
             f"{len(pkg.requirements.constraints)} constraints" if pkg.requirements.constraints else ""]
    if any(found):
        typer.echo("  found " + ", ".join(f for f in found if f))
    best = providers.suggest(pkg)[0]
    typer.echo(f"  next: relay work open {pkg.short} --to {pkg.execution.preferred_provider or best['provider']}")


@cmd()
def create(title: str = typer.Argument(None, help="Short title (taken from the text when omitted)"),
           goal: str = typer.Option("", help="The expected outcome"),
           text: str = typer.Option(None, help="Specification text (imported: kept as data)"),
           stdin: bool = typer.Option(False, "--stdin", help="Read the specification from standard input"),
           paste: bool = typer.Option(False, "--paste", help="Read the specification from the clipboard"),
           text_file: str = typer.Option(None, "--text-file", help="Read the specification from a file"),
           source: str = typer.Option("user", "--from", help="Where it comes from: chatgpt, claude_web, gemini..."),
           project: str = typer.Option(None, help="Project folder ('.' for this one)"),
           task_type: str = typer.Option(None, "--type", help=f"One of: {', '.join(TASK_TYPES)}"),
           priority: str = typer.Option("normal", help="low, normal, high or urgent"),
           accept: list[str] = typer.Option([], "--accept", help="An acceptance criterion (repeatable)"),
           constraint: list[str] = typer.Option([], "--constraint", help="A constraint (repeatable)"),
           file: list[str] = typer.Option([], "--file", help="A relevant project file (repeatable)"),
           to: str = typer.Option(None, "--to", help="Preferred provider"),
           ready: bool = typer.Option(False, "--ready", help="Approve it now (from your terminal)"),
           as_json: bool = typer.Option(False, "--json")):
    """Create a work package. Only a title is needed; a pasted spec is structured without any AI call."""
    body = _read_text(text, paste, stdin, text_file)
    if not title and not body.strip():
        raise ValueError("give a title, or a specification with --text, --stdin, --paste or --text-file")
    pkg = build(title=title, text=body, goal=goal, provider=providers.get_provider(source).id if source != "user" else "user",
                capture_method="cli", project=project, task_type=task_type, priority=priority, acceptance=accept,
                constraints=constraint, files=file, destination=providers.get_provider(to).id if to else None)
    _create(pkg, ready, as_json)


@cmd()
def paste(source: str = typer.Option("chatgpt", "--from", help="Where you copied it from"),
          project: str = typer.Option(None, help="Project folder ('.' for this one)"),
          to: str = typer.Option(None, "--to", help="Preferred provider"),
          title: str = typer.Option(None, help="Title (else taken from the text)"),
          as_json: bool = typer.Option(False, "--json")):
    """Create a work package from what you just copied (e.g. a spec ChatGPT wrote)."""
    body = read_clipboard()
    if not body.strip():
        raise ValueError("the clipboard is empty")
    pkg = build(title=title, text=body, provider=providers.get_provider(source).id, capture_method="manual",
                project=project, destination=providers.get_provider(to).id if to else None)
    _create(pkg, False, as_json)


# ---------------------------------------------------------------- reading


@cmd()
def show(ref: str, for_agent: bool = typer.Option(False, "--for-agent", help="The brief an agent works from"),
         history: bool = typer.Option(False, "--history", help="Also list what happened"),
         as_json: bool = typer.Option(False, "--json")):
    """Show one work package."""
    store = _store()
    pkg = store.get(ref)
    results = store.results(pkg)
    if as_json:
        return _out({"package": pkg.dump(), "results": [r.dump() for r in results],
                     "history": store.history(pkg) if history else None, "suggested": providers.suggest(pkg)[:3]})
    typer.echo(brief.render(pkg, results, for_agent=for_agent, context=resolve(pkg) if for_agent else None))
    if history:
        typer.echo("## History\n")
        for e in store.history(pkg):
            typer.echo(f"- {local(e['at']):%Y-%m-%d %H:%M} {e['type']} by {e['actor']}"
                       + (f" {json.dumps(e['data'], ensure_ascii=False)}" if e.get("data") else ""))
    if not for_agent:
        hint = {"incoming": f"relay work open {pkg.short} --to <tool>", "ready": f"relay work open {pkg.short}",
                "review_needed": f"relay work accept {pkg.short}  |  relay work review {pkg.short} --to chatgpt  |  "
                                 f"relay work rework {pkg.short} --corrections \"...\"",
                "blocked": f"relay work unblock {pkg.short}", "failed": f"relay work rework {pkg.short} --corrections \"...\""}
        if pkg.status in hint:
            typer.echo(f"next: {hint[pkg.status]}")


@cmd()
def suggest(ref: str, as_json: bool = typer.Option(False, "--json")):
    """Which tool fits this package, from what is installed and the kind of work. No AI involved."""
    rows = providers.suggest(_store().get(ref))
    if as_json:
        return _out(rows)
    for r in rows:
        typer.echo(f"{r['provider']:<12} {r['status']:<14} {r['why']}")


# ---------------------------------------------------------------- moving work


@cmd(name="open")
def open_(ref: str, to: str = typer.Option(None, "--to", help="The tool to work on it (default: the best available)"),
          launch: bool = typer.Option(False, "--launch", help="Also open the tool (new terminal, or the browser)"),
          copy: bool = typer.Option(True, "--copy/--no-copy", help="Copy the prompt to the clipboard"),
          as_json: bool = typer.Option(False, "--json")):
    """Hand a package to a tool: route it, approve it (you, at your terminal), and get the one line to give the tool."""
    store = _store()
    pkg = store.get(ref)
    prov = providers.get_provider(to) if to else providers.get_provider(
        pkg.execution.preferred_provider or providers.suggest(pkg)[0]["provider"])
    pkg = store.route(pkg.package_id, prov.id, actor="user", via="cli", approve=human())
    if prov.category == "reasoning":
        text = brief.render(pkg, store.results(pkg))
    else:
        text = brief.handoff_prompt(pkg, prov.name)
    copied = providers.copy_to_clipboard(text) if copy else False
    done = providers.launch(prov, text if prov.category != "reasoning" else "", Path(pkg.project.root)
                            if pkg.project.root else None) if launch else ""
    if as_json:
        return _out({"id": pkg.short, "provider": prov.id, "status": pkg.status, "approved": bool(pkg.approvals),
                     "prompt": text, "copied": copied, "launched": done})
    typer.echo(f"{pkg.short} -> {prov.name} ({pkg.status}{'' if pkg.approvals else ', NOT approved yet'})")
    if prov.category == "reasoning":
        typer.echo(f"The brief is {'in your clipboard' if copied else 'below'}: paste it into {prov.name}.")
        if not copied:
            typer.echo(text)
    else:
        typer.echo(("Copied. " if copied else "") + "Give this to " + prov.name + ":\n\n  " + text + "\n")
        if not prov.installed() and prov.binary:
            typer.echo(f"note: '{prov.binary}' is not on PATH here.")
    if done:
        typer.echo(done)
    if not pkg.approvals:
        typer.echo(f"It cannot start until you approve it in your own terminal: relay work approve {pkg.short}")


@cmd()
def approve(ref: str, note: str = typer.Option("", help="Why, or under which conditions")):
    """Approve a package to be worked on with its permissions. Run it yourself, in an interactive terminal."""
    if not human():
        raise PermissionError("approval needs a person at a terminal: run this yourself, not through an agent")
    pkg = _store().approve(ref, by="user", via="cli", note=note)
    typer.echo(f"Approved {pkg.short} ({pkg.status}). {brief.permissions_line(pkg)}")


@cmd()
def start(ref: str, provider: str = typer.Option(..., help="Who is working on it, e.g. claude_code"),
          agent: str = typer.Option(None, help="Model or agent name"),
          session: str = typer.Option(None, help="Session id")):
    """Record that a tool started on the package (agents run this, or use the MCP tool)."""
    pkg = _store().start(ref, providers.get_provider(provider).id, agent=agent, session=session)
    typer.echo(f"Started {pkg.short} as {pkg.lifecycle.assigned_provider}. Report with: relay work result {pkg.short} ...")


@cmd()
def block(ref: str, reason: str = typer.Option(..., help="What blocks it and what is needed")):
    """Mark a package blocked, with the reason."""
    pkg = _store().block(ref, reason, actor="user" if human() else "agent")
    typer.echo(f"{pkg.short} is blocked: {reason}")


@cmd()
def unblock(ref: str):
    """Put a blocked package back to ready."""
    pkg = _store().unblock(ref)
    typer.echo(f"{pkg.short} is ready again.")


@cmd()
def note(ref: str, text: str = typer.Argument(None),
         kind: str = typer.Option("note", help="note, decision or correction"),
         stdin: bool = typer.Option(False, "--stdin")):
    """Add a note to a package."""
    body = sys.stdin.read() if stdin else (text or "")
    if kind not in ("note", "decision", "correction"):
        raise ValueError("kind is note, decision or correction")
    pkg = _store().note(ref, body, kind=kind, author="user" if human() else "agent",
                        trust="user" if human() else "agent")
    typer.echo(f"Noted on {pkg.short}.")


@cmd()
def result(ref: str,
           status: str = typer.Option(..., help="completed, partial, blocked, failed or needs_review"),
           summary: str = typer.Option(..., help="What was done, in a few sentences"),
           provider: str = typer.Option(None, help="Who did it (default: the assigned provider)"),
           agent: str = typer.Option(None, help="Model or agent name"),
           file: list[str] = typer.Option([], "--file", help="A file you changed (repeatable)"),
           test: list[str] = typer.Option([], "--test", help="A test you ran that passed: 'command: outcome'"),
           failed_test: list[str] = typer.Option([], "--failed-test", help="A test you ran that failed"),
           skipped: list[str] = typer.Option([], "--skipped", help="A test you did not run, and why"),
           decision: list[str] = typer.Option([], "--decision"), limitation: list[str] = typer.Option([], "--limitation"),
           remaining: list[str] = typer.Option([], "--remaining"), evidence: list[str] = typer.Option([], "--evidence"),
           session: str = typer.Option(None, help="Session id"),
           from_json: str = typer.Option(None, "--from-json", help="A Result Package JSON file instead of options"),
           as_json: bool = typer.Option(False, "--json")):
    """Report the result of the work. Relay adds which files really changed; a person then accepts it."""
    store = _store()
    pkg = store.get(ref)
    if from_json:
        data = json.loads(Path(from_json).read_text(encoding="utf-8"))
    else:
        data = {"provider": providers.get_provider(provider).id if provider else (pkg.lifecycle.assigned_provider or "human"),
                "agent": agent, "status": status, "summary": summary, "files_changed": file,
                "tests": {"executed": test + failed_test, "passed": test, "failed": failed_test, "skipped": skipped},
                "decisions": decision, "limitations": limitation, "remaining_work": remaining, "evidence": evidence,
                "session_reference": session}
    pkg, res = store.submit_result(pkg.package_id, data, actor="user" if human() else "agent")
    if as_json:
        return _out({"id": pkg.short, "status": pkg.status, "result": res.dump()})
    o = res.observed
    typer.echo(f"Result stored for {pkg.short}: {res.status}; package is now {pkg.status.replace('_', ' ')}.")
    if o.method == "file_hashes":
        typer.echo(f"  Relay observed: {len(o.files_changed)} changed, {len(o.files_added)} new, {len(o.files_removed)} deleted")
        if o.claimed_but_unchanged:
            typer.echo(f"  reported but unchanged on disk: {', '.join(o.claimed_but_unchanged[:8])}")
        if o.changed_but_unclaimed:
            typer.echo(f"  changed but not reported: {', '.join(o.changed_but_unclaimed[:8])}")
    else:
        typer.echo(f"  changes not observed: {o.note}")


@cmd()
def review(ref: str, to: str = typer.Option("chatgpt", "--to", help="Who reviews: chatgpt, claude_web, gemini, codex..."),
           launch: bool = typer.Option(False, "--launch", help="Also open the reviewer"),
           copy: bool = typer.Option(True, "--copy/--no-copy")):
    """Ask another AI to review the latest result. Chat tools get a compact review request on the clipboard;
    execution agents get a review work package of their own."""
    store = _store()
    pkg = store.get(ref)
    prov = providers.get_provider(to)
    if prov.category == "reasoning":
        text = brief.review_request(pkg, store.results(pkg))
        copied = providers.copy_to_clipboard(text) if copy else False
        with store._lock():
            store._emit("work_package.review_requested", pkg.package_id, "user", {"reviewer": prov.id})
        typer.echo(f"Review request for {pkg.short} {'copied' if copied else 'below'}: paste it into {prov.name}.")
        if not copied:
            typer.echo(text)
        if launch:
            typer.echo(providers.launch(prov, "", None))
        typer.echo(f"Then copy the answer and run: relay work feedback {pkg.short} --from {prov.id}")
        return
    results = store.results(pkg)
    if not results:
        raise ValueError(f"work package {pkg.short} has no result to review yet")
    sub = build(title=f"Review: {pkg.intent.title}"[:200], goal=f"Review the result of work package {pkg.short} against "
                f"its goal and acceptance criteria; list concrete corrections.", task_type="review",
                description=brief.review_request(pkg, results), provider="relay", project=pkg.project.root,
                acceptance=["Every acceptance criterion of the original package is checked",
                            "Corrections are concrete and point at files"], destination=prov.id,
                permissions={"read_files": True, "modify_files": False}, parent=pkg.package_id)
    sub, _ = store.create(sub, actor="user")
    sub = store.route(sub.package_id, prov.id, actor="user", via="cli", approve=human())
    with store._lock():
        store._emit("work_package.review_requested", pkg.package_id, "user", {"reviewer": prov.id, "review_package": sub.short})
    typer.echo(f"Review package {sub.short} created for {prov.name} (read-only). Give it this:\n\n  "
               f"{brief.handoff_prompt(sub, prov.name)}")


@cmd()
def feedback(ref: str, text: str = typer.Argument(None, help="The review (else --paste or --stdin)"),
             source: str = typer.Option("chatgpt", "--from"),
             paste: bool = typer.Option(False, "--paste", help="Read it from the clipboard"),
             stdin: bool = typer.Option(False, "--stdin")):
    """Attach a review you got from another AI (kept as untrusted data until you act on it)."""
    body = _read_text(text, paste or not (text or stdin), stdin, None)
    pkg = _store().note(ref, body, kind="review", author=providers.get_provider(source).id, trust="untrusted")
    typer.echo(f"Review attached to {pkg.short}. Send corrections with: relay work rework {pkg.short} --use-review")


@cmd()
def accept(ref: str, note: str = typer.Option("", help="Anything to remember")):
    """Accept the latest result: the package is completed."""
    if not human():
        raise PermissionError("accepting a result needs a person at a terminal")
    pkg = _store().accept(ref, note)
    typer.echo(f"{pkg.short} completed.")


@cmd()
def rework(ref: str, corrections: str = typer.Option("", help="What to correct"),
           use_review: bool = typer.Option(False, "--use-review", help="Use the latest attached review as corrections"),
           to: str = typer.Option(None, "--to", help="Send it to another tool this time")):
    """Send a package back for another round, with corrections (from you, or from a review)."""
    store = _store()
    pkg = store.get(ref)
    text = corrections
    if use_review:
        reviews = [n for n in pkg.notes if n.kind == "review"]
        if not reviews:
            raise ValueError(f"no review attached to {pkg.short}: relay work feedback {pkg.short} first")
        text = (text + "\n\n" if text else "") + f"From the review by {reviews[-1].author}:\n{reviews[-1].text}"
    if not text.strip():
        raise ValueError("say what to correct: --corrections \"...\" or --use-review")
    pkg = store.rework(ref, text, provider=to)
    who = pkg.lifecycle.assigned_provider or "the tool"
    typer.echo(f"{pkg.short} is ready for another round with {who}. relay work open {pkg.short}")


@cmd()
def fail(ref: str, reason: str = typer.Option(...)):
    """Give up on a package, with the reason (it can be retried later)."""
    pkg = _store().fail(ref, reason)
    typer.echo(f"{pkg.short} marked failed.")


@cmd()
def archive(ref: str, undo: bool = typer.Option(False, "--undo")):
    """Hide a package from the inbox (nothing is deleted)."""
    pkg = _store().archive(ref, not undo)
    typer.echo(f"{pkg.short} {'archived' if pkg.archived else 'back in the inbox'}.")


# ---------------------------------------------------------------- files


@cmd()
def export(ref: str, output: str = typer.Option(None, help="File to write (default: <id>.relaywork.json here)")):
    """Write one portable file with the package, its results and its history."""
    store = _store()
    bundle = store.export(ref)
    path = Path(output or f"{bundle['package']['package_id'][:8]}.relaywork.json")
    path.write_text(json.dumps(bundle, indent=1, ensure_ascii=False), encoding="utf-8")
    typer.echo(f"Wrote {path}")


@cmd(name="import")
def import_(file: str, as_json: bool = typer.Option(False, "--json")):
    """Import a package exported elsewhere. It arrives as incoming and unapproved."""
    path = Path(file)
    if path.stat().st_size > 2_000_000:
        raise ValueError("that file is over 2 MB: not a Relay work package")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except ValueError:
        raise ValueError(f"{file} is not valid JSON")
    pkg, duplicate = _store().import_(data, origin=path.name)
    if as_json:
        return _out({"id": pkg.short, "package_id": pkg.package_id, "duplicate": duplicate})
    typer.echo(f"{'Already here' if duplicate else 'Imported'}: {pkg.short} \"{pkg.intent.title}\" (incoming)")


# ---------------------------------------------------------------- providers, status, schema


@cmd(name="providers")
def providers_(as_json: bool = typer.Option(False, "--json")):
    """The AI tools Relay knows, and how each is really connected on this computer."""
    rows = providers.all_providers()
    if as_json:
        return _out(rows)
    for r in rows:
        methods = ", ".join(f"{m['kind']}: {m['status'].replace('_', ' ')}" for m in r["methods"])
        typer.echo(f"{r['name']:<22} {r['status'].replace('_', ' '):<14} {methods}")
    typer.echo("\nconnected = an MCP client starts `relay mcp`; available = installed, hand over by command; "
               "extension/manual = through the browser extension or copy and paste.")


@cmd()
def connect(provider: str, run: bool = typer.Option(False, "--run", help="Run the provider's own command now")):
    """How to let a tool reach Relay over MCP (its own registration command; Relay edits no other tool's files)."""
    prov = providers.get_provider(provider)
    command = providers.connect_command(prov)
    if command:
        line = " ".join(command)
        if run:
            if not prov.installed():
                raise ValueError(f"{prov.binary} is not on PATH")
            done = subprocess.run(command, capture_output=True, encoding="utf-8", errors="replace", timeout=60)
            typer.echo((done.stdout or done.stderr).strip())
            if done.returncode:
                raise ValueError(f"{prov.binary} refused it (exit {done.returncode})")
            return
        typer.echo(f"Run this to connect {prov.name}:\n  {line}")
        return
    snippet = providers.CONNECT_SNIPPETS.get(prov.id)
    if snippet:
        typer.echo(f"Add this to {snippet[0]}:\n{snippet[1]}")
        return
    typer.echo(f"{prov.name} has no MCP client Relay can use here. "
               + ("Use the browser extension or relay work paste." if prov.site else ""))


@cmd()
def summary(as_json: bool = typer.Option(True, "--json/--text")):
    """Counts for the Companion and status bars."""
    data = _store().summary()
    if as_json:
        return _out(data)
    c = data["counts"]
    typer.echo(f"{data['needs_attention']} need you · {c['in_progress']} in progress · {c['ready']} ready · "
               f"{c['completed']} completed")


@cmd()
def events(since: int = typer.Option(0, help="Only after this sequence number"),
           limit: int = typer.Option(100, min=1, max=1000)):
    """The Work Exchange event log as JSON lines, for adapters."""
    for e in _store().events(since, limit):
        typer.echo(json.dumps(e, ensure_ascii=False))


@cmd()
def schema(write: bool = typer.Option(False, "--write", help="Write them to docs/protocol/")):
    """The JSON Schemas of the Work Package and the Result Package."""
    found = schemas()
    if write:
        folder = Path("docs/protocol")
        folder.mkdir(parents=True, exist_ok=True)
        for name, body in found.items():
            (folder / name).write_text(json.dumps(body, indent=1) + "\n", encoding="utf-8")
            typer.echo(f"wrote {folder / name}")
        return
    _out(found)


@cmd()
def doctor():
    """Check the Work Exchange store."""
    store = _store()
    problems = store.doctor()
    typer.echo(f"store: {store.dir}")
    typer.echo(f"packages: {len(store.all(include_archived=True))}")
    from .bridge import state
    s = state()
    typer.echo(f"browser bridge: {'paired with ' + ', '.join(s.get('browsers', [])) if s.get('extension_ids') else 'not installed'}")
    for p in problems:
        typer.echo(f"problem: {p}")
    if problems:
        raise typer.Exit(1)
    typer.echo("ok")


# ---------------------------------------------------------------- bridge


@cmd(group=bridge_app, name="install")
def bridge_install(extension_id: str = typer.Option(..., "--extension-id", help="From chrome://extensions"),
                   browser: str = typer.Option("chrome", help="chrome, edge, brave or chromium")):
    """Let the Relay browser extension reach Relay on this computer (native messaging, no network port)."""
    from .bridge import install
    done = install(extension_id, browser)
    typer.echo(f"Bridge installed for {browser}.\n  manifest: {done['manifest']}\n  registered: {done['registered']}\n"
               "Reload the extension, then click its icon: it should say 'Connected to Relay'.")


@cmd(group=bridge_app, name="status")
def bridge_status():
    """Whether the bridge is installed, and for which extension."""
    from .bridge import state
    s = state()
    if not s.get("extension_ids"):
        typer.echo("Not installed: relay work bridge install --extension-id <id>")
        return
    typer.echo(f"Installed {s.get('installed_at', '')} for {', '.join(s.get('browsers', []))}; "
               f"extension {', '.join(s['extension_ids'])}")


@cmd(group=bridge_app, name="uninstall")
def bridge_uninstall():
    """Remove the bridge registration."""
    from .bridge import uninstall
    uninstall()
    typer.echo("Bridge removed.")


def register(main: typer.Typer) -> None:
    """Called by relay.cli: adds `relay work` and `relay mcp`."""
    main.add_typer(app, name="work")

    @main.command("mcp")
    def mcp_command():
        """Run the Relay MCP server on stdio (for Claude Code, Codex, Gemini CLI, Cursor...).

        Register it with your tool, e.g.:  claude mcp add --scope user relay -- relay mcp"""
        from .mcp import serve
        serve()
