"""`relay companion ...` commands of the personal-companion core. Imported lazily by companion.py."""
from __future__ import annotations

import json
from pathlib import Path

import typer

from . import companion_actions as actions
from . import companion_context as context
from . import companion_core as core
from . import companion_voice as voice
from . import instant_access as access

app = typer.Typer(no_args_is_help=False, add_help_option=False)
ROOT = typer.Option(None, "--root", help="The project folder (default: here).")


def _only_a_person(what: str) -> None:
    """Settings that widen what the companion may do need a person at a terminal, like `relay work approve`.
    A guard against an agent's shell tool, not a security boundary."""
    from .work.cli import human
    if not human():
        typer.echo(f"refused: only a person at a terminal can {what}", err=True)
        raise typer.Exit(1)


def _root(root: Path | None) -> Path:
    return Path(root or Path.cwd()).resolve()


def _say(result: actions.Result, json_out: bool) -> None:
    if json_out:
        typer.echo(json.dumps(result.as_dict(), ensure_ascii=False, indent=2))
        return
    typer.echo(f"[{result.id}] {result.status}" + (f": {result.reason}" if result.reason else ""))
    for step in result.steps:
        typer.echo(f"  {step['adapter']}: {'verified' if step['verified'] else 'NOT verified'} {json.dumps(step['result'], ensure_ascii=False)[:300]}")
    if result.status not in ("done", "awaiting_approval"):
        raise typer.Exit(1)


@app.command("ask")
def ask(request: str = typer.Argument(..., help="A typed request, e.g. 'status', 'copia testo', 'nota idee: ...'"),
        root: Path = ROOT, json_out: bool = typer.Option(False, "--json")):
    """Run a request through the lifecycle. Rules decide; no AI is called."""
    plan = context.route(request)
    if plan is None:
        typer.echo("No rule matches this request and no language model is configured, so I did nothing.", err=True)
        raise typer.Exit(2)
    _say(actions.submit(_root(root), request, plan), json_out)


@app.command("permissions")
def permissions():
    """Show the permission levels and your ceiling. Only you can change it, with: relay companion ceiling N."""
    ceiling = core.config()["ceiling"]
    for level, name in core.LEVELS.items():
        typer.echo(f"{'>' if level == ceiling else ' '} {level} {name}")
    typer.echo("Never available: " + ", ".join(core.EXCLUDED))


@app.command("ceiling")
def ceiling(level: int = typer.Argument(..., min=0, max=4)):
    """Set the highest level the companion may act at (you, by hand; no action can do this)."""
    _only_a_person("change the ceiling")
    core.set_option("ceiling", level)
    typer.echo(f"ceiling is now {level} ({core.LEVELS[level]})")


@app.command("option")
def option(key: str, value: str):
    _only_a_person("change an option")
    """Change a setting: window_title, voice (true|false), quiet_from, quiet_to (HH:MM), max_per_hour."""
    current = core.DEFAULTS.get(key)
    if isinstance(current, bool):
        if value.lower() not in ("true", "false"):
            typer.echo("that setting is true or false", err=True)
            raise typer.Exit(1)
        parsed = value.lower() == "true"
    elif isinstance(current, int):
        parsed = int(value)
    else:
        parsed = value
    try:
        core.set_option(key, parsed)
    except ValueError as why:
        typer.echo(str(why), err=True)
        raise typer.Exit(1)
    typer.echo(f"{key} = {parsed}")


@app.command("audit")
def audit(limit: int = typer.Option(20), verify: bool = typer.Option(False, "--verify")):
    """What the companion did, in order. --verify checks that the log was not edited."""
    if verify:
        intact, count, why = core.audit_verify()
        typer.echo(f"{'intact' if intact else 'BROKEN'}: {count} entries, {why}")
        raise typer.Exit(0 if intact else 1)
    for row in core.audit_entries(limit):
        typer.echo(f"{row.get('t')} {row.get('actor')} {row.get('kind')} {row.get('action') or ''} {json.dumps(row.get('detail'), ensure_ascii=False)}")


@app.command("halt")
def halt():
    """Stop button for actions: nothing new starts and a running plan halts before its next step. (`stop` closes the app.)"""
    core.request_stop()
    typer.echo("halted; resume with: relay companion resume")


@app.command("resume")
def resume():
    """Clear the halt so actions can run again."""
    core.clear_stop()
    typer.echo("resumed")


@app.command("pending")
def pending():
    """Actions waiting for your approval."""
    rows = actions.pending()
    for r in rows:
        typer.echo(f"{r['id']} level {r['level']}{' (used untrusted text)' if r['tainted'] else ''}: {r['request']}  -> {[s[0] for s in r['steps']]}")
    if not rows:
        typer.echo("nothing waiting")


@app.command("approve")
def approve(ident: str, json_out: bool = typer.Option(False, "--json")):
    _say(actions.approve(ident), json_out)


@app.command("reject")
def reject(ident: str):
    typer.echo("rejected" if actions.reject(ident) else "no pending action with that id")


@app.command("suggest")
def suggest(root: Path = ROOT, json_out: bool = typer.Option(False, "--json")):
    """One initiative pass: what is worth your attention now, with the evidence. Respects the attention budget."""
    shown = context.check(_root(root))
    if json_out:
        typer.echo(json.dumps(shown, ensure_ascii=False, indent=2))
        return
    for s in shown:
        typer.echo(f"[{s['id']}] {s['text']}  evidence: {json.dumps(s['evidence'], ensure_ascii=False)}")
    if not shown:
        typer.echo("nothing to suggest")


@app.command("answer")
def answer(ident: str, accept: bool = typer.Option(False, "--accept"), root: Path = ROOT):
    """Tell the companion if a suggestion was useful. Dismissals make it wait longer, then stop."""
    typer.echo("noted" if context.answer(_root(root), ident, accept) else "no suggestion with that id")


@app.command("mute")
def mute(minutes: int = typer.Argument(60, min=0)):
    context.mute(minutes)
    typer.echo(f"no suggestions for {minutes} minutes")


@app.command("intent")
def intent(text: str = typer.Argument(None), done: str = typer.Option(None, "--done"), root: Path = ROOT):
    """What you want from this project: `intent "finish the login"`, `intent --done ID`, or no argument to list."""
    project = _root(root)
    if done:
        typer.echo("done" if core.finish_intent(project, done) else "no open intent with that id")
    elif text:
        typer.echo("added " + core.add_intent(project, text)["id"])
    else:
        for i in core.intents(project):
            typer.echo(f"{i['id']}  {i['text']}")


@app.command("extension")
def extension(file: Path = typer.Argument(None, help="A manifest to validate and install; no argument lists installed ones.")):
    """Declarative extensions: fixed commands, validated parameters, no shell, never above your ceiling."""
    if file is None:
        for adapter in actions.registry().values():
            typer.echo(f"{adapter.id}  level {adapter.level}  {adapter.description}")
        return
    try:
        typer.echo("installed " + actions.install_extension(file))
    except (ValueError, OSError) as why:
        typer.echo("refused: " + str(why), err=True)
        raise typer.Exit(1)


ia = typer.Typer(no_args_is_help=True, add_help_option=False, help="Instant Access: what the launcher calls.")
app.add_typer(ia, name="ia")


def _emit(data: dict, json_out: bool) -> None:
    if json_out:
        typer.echo(json.dumps(data, ensure_ascii=False, indent=2))


@ia.command("context")
def ia_context(root: Path = ROOT, app_title: str = typer.Option("", "--app-title"), app_process: str = typer.Option("", "--app-process"),
               clipboard: bool = typer.Option(False, "--clipboard", help="Read the clipboard once (needs: option clipboard true)."),
               json_out: bool = typer.Option(True, "--json/--text")):
    """The context a request would use, each item marked verified, inferred or unavailable. Reads nothing that an option forbids."""
    ctx = access.gather(_root(root), app={"title": app_title, "process": app_process} if app_title else None, want_clipboard=clipboard)
    _emit({"context": access.public(ctx), "envelope": access.envelope(ctx),
           "envelope_tokens_estimated": access.estimate_tokens(access.envelope(ctx))}, json_out)


@ia.command("ask")
def ia_ask(request: str = typer.Argument(..., help="Put -- before the text so that text starting with - is not read as an option."),
           root: Path = ROOT, app_title: str = typer.Option("", "--app-title"), app_process: str = typer.Option("", "--app-process"),
           clipboard: bool = typer.Option(False, "--clipboard"), json_out: bool = typer.Option(True, "--json/--text")):
    """Categorize a request, choose the cheapest road (rules first, AI only if you turned a provider on), run it through the lifecycle."""
    import uuid
    project = _root(root)
    started = __import__("time").perf_counter()
    decision = access.categorize(request)
    out = {"category": decision["category"], "path": decision["path"]}
    if decision["plan"] is None:
        out.update(status="refused", reason="No rule understands this and no AI provider is on, so I did nothing. "
                   "To let Claude answer such requests: relay companion option ai_provider claude", id=None)
        _emit(out, json_out)
        raise typer.Exit(2)
    # Idempotency: the same request, for the same project, already waiting for approval is not queued twice.
    twin = next((r for r in actions.pending() if r["request"] == " ".join(request.split())[:200] and r["root"] == str(project)), None)
    if twin:
        out.update(status="awaiting_approval", id=twin["id"], steps=[], duplicate=True, tainted=twin["tainted"],
                   reason="the same request is already waiting for your approval: relay companion approve " + twin["id"])
        _emit(out, json_out)
        return
    ident = uuid.uuid4().hex[:8]
    tainted = False
    if decision["path"] == "ai":
        app_info = {"title": app_title, "process": app_process} if app_title else None
        ctx = access.gather(project, app=app_info, want_clipboard=clipboard)
        selected = ctx.get("selected", {}).get("value")
        tainted = access.uses_untrusted(ctx)
        access.save_context(ident, app_info, selected.text if tainted else None)
    result = actions.submit(project, request, decision["plan"], tainted=tainted, ident=ident)
    if result.status != "awaiting_approval":
        access.drop_context(ident)
    out.update(result.as_dict())
    out["tainted"] = tainted
    out["ms"] = round((__import__("time").perf_counter() - started) * 1000)
    _emit(out, json_out)
    if result.status not in ("done", "awaiting_approval"):
        raise typer.Exit(1)


tutor = typer.Typer(no_args_is_help=True, add_help_option=False, help="The tutor: learn, understand, build and think with Relay.")
app.add_typer(tutor, name="tutor")
memory = typer.Typer(no_args_is_help=True, add_help_option=False, help="What the tutor remembers about what you study.")
tutor.add_typer(memory, name="memory")
providers_app = typer.Typer(no_args_is_help=True, add_help_option=False, help="AI providers you declared. None ships and none is on by default.")
tutor.add_typer(providers_app, name="providers")


def _tutor():
    from . import companion_tutor
    return companion_tutor


@tutor.command("ask")
def tutor_ask(text: str = typer.Argument(..., help="Put -- before the text if it starts with -."), root: Path = ROOT,
              provider: str = typer.Option(None, "--provider", help="Choose the provider yourself."),
              clipboard: bool = typer.Option(False, "--clipboard"), yes: bool = typer.Option(False, "--yes", help="Go ahead with the request shown."),
              json_out: bool = typer.Option(False, "--json")):
    """One tutor turn. Nothing leaves the computer unless you add --yes after seeing what would be sent."""
    t = _tutor()
    project = _root(root)
    out = t.respond(project, text, provider=provider, want_clipboard=clipboard)
    if out["mode"] == "local_action":
        _say(actions.submit(project, text, out["plan"]), json_out)
        return
    sent = None
    if out.get("plan") and yes:
        sent = actions.submit(project, text, out["plan"], tainted=bool(out.get("tainted")))
    if json_out:
        typer.echo(json.dumps({**out, "plan": [list(s) for s in out["plan"]] if out.get("plan") else None,
                               "result": sent.as_dict() if sent else None}, ensure_ascii=False, indent=2))
    else:
        typer.echo(f"[{out['mode']} - livello {out['level']}]")
        typer.echo(out["text"] or "")
        if sent:
            typer.echo(f"\n[{sent.id}] {sent.status}" + (f": {sent.reason}" if sent.reason else ""))
            for step in sent.steps:
                typer.echo(str(step["result"].get("answer", step["result"]))[:3000])
        elif out.get("plan"):
            typer.echo("Non ho inviato nulla. Per procedere ripeti il comando con --yes.")
        if out.get("next"):
            typer.echo(out["next"])
    if sent and sent.status not in ("done", "awaiting_approval"):
        raise typer.Exit(1)


@tutor.command("answer")
def tutor_answer(topic: str, answer: str):
    """Answer the question of the current lesson."""
    out = _tutor().answer_lesson(topic, answer)
    typer.echo(out["text"])
    if not out["ok"]:
        raise typer.Exit(1)


@tutor.command("activity")
def tutor_activity(root: Path = ROOT):
    """What the AI agents are doing in this project, only as they declared it to Relay."""
    typer.echo(_tutor().explain_activity(_root(root))["text"])


@tutor.command("status")
def tutor_status():
    """Which providers are usable now and what still works without any."""
    t = _tutor()
    choice = t.decide_provider("general")
    typer.echo("provider per domande generali: " + (choice["provider"] or "nessuno") + " - " + choice["why"])
    typer.echo("sempre disponibile in locale: " + "; ".join(t.offline_capabilities()))


@memory.command("show")
def memory_show():
    from . import companion_learning as learning
    for row in learning.show():
        typer.echo(json.dumps(row, ensure_ascii=False))


@memory.command("forget")
def memory_forget(topic: str = typer.Argument(None, help="A topic id, or nothing to forget everything.")):
    from . import companion_learning as learning
    typer.echo(f"removed {learning.forget(topic)}")


@memory.command("correct")
def memory_correct(topic: str, field: str, value: str):
    from . import companion_learning as learning
    try:
        typer.echo("corrected" if learning.correct(topic, field, value) else "no such topic")
    except ValueError as why:
        typer.echo(str(why), err=True)
        raise typer.Exit(1)


@memory.command("block")
def memory_block(topic: str):
    from . import companion_learning as learning
    learning.block(topic)
    typer.echo("blocked: it is not remembered any more")


@memory.command("switch")
def memory_switch(state: str = typer.Argument(..., help="on or off")):
    from . import companion_learning as learning
    learning.set_enabled(state.lower() == "on")
    typer.echo("learning memory " + ("on" if state.lower() == "on" else "off"))


@providers_app.command("list")
def providers_list():
    from . import companion_exchange as ex
    typer.echo("found on this computer, not configured: " + (", ".join(ex.detect()) or "none"))
    for name, spec in ex.providers().items():
        typer.echo(f"{name}  {'on' if spec['enabled'] else 'off'}  {'local' if spec['local'] else 'remote'}  caps={','.join(spec['caps'])}  argv={spec['argv']}")


@providers_app.command("add")
def providers_add(name: str, caps: str = typer.Option(..., "--caps", help="e.g. code,files,review"),
                  local: bool = typer.Option(False, "--local"), argv: list[str] = typer.Argument(..., help="The command, e.g. claude -p")):
    """Declare a provider. Only you can; the request is sent on its standard input, never inside the command."""
    _only_a_person("declare a provider")
    from . import companion_exchange as ex
    try:
        ex.add_provider(name, argv, [c.strip() for c in caps.split(",") if c.strip()], local)
    except ValueError as why:
        typer.echo("refused: " + str(why), err=True)
        raise typer.Exit(1)
    typer.echo("added " + name)


@providers_app.command("remove")
def providers_remove(name: str):
    from . import companion_exchange as ex
    typer.echo("removed" if ex.remove_provider(name) else "no such provider")


@providers_app.command("switch")
def providers_switch(name: str, state: str = typer.Argument(..., help="on or off")):
    if state.lower() == "on":
        _only_a_person("switch a provider on")
    from . import companion_exchange as ex
    typer.echo("done" if ex.set_provider_enabled(name, state.lower() == "on") else "no such provider")


@providers_app.command("prefer")
def providers_prefer(name: str = typer.Argument(None)):
    from . import companion_exchange as ex
    typer.echo("done" if ex.prefer(name) else "no such provider")


@tutor.command("package")
def tutor_package(ident: str, provider: str = typer.Option(None, "--provider"), root: Path = ROOT):
    """Show exactly what a work package contains and where it would go."""
    from . import companion_exchange as ex
    try:
        typer.echo(ex.preview(ex.load_package(_root(root), ident), provider))
    except (OSError, ValueError) as why:
        typer.echo(str(why), err=True)
        raise typer.Exit(1)


@tutor.command("send")
def tutor_send(ident: str, provider: str = typer.Option(..., "--provider"), root: Path = ROOT, json_out: bool = typer.Option(False, "--json")):
    """Send a package to a provider you declared. This always waits for your approval (relay companion approve ID)."""
    _say(actions.submit(_root(root), f"send package {ident} to {provider}", [("provider.send", {"package": ident, "provider": provider})]), json_out)


@tutor.command("results")
def tutor_results(root: Path = ROOT):
    from . import companion_exchange as ex
    rows = ex.results(_root(root))
    for data in rows:
        typer.echo(f"{data['id']}  from {data['provider']}  work {data['work']}  exit {data['returncode']}  "
                   f"changed {len(data['observed']['changed_files'])}  {data['status']} ({data['verification']})")
    if not rows:
        typer.echo("no results yet")


@tutor.command("result")
def tutor_result(ident: str, root: Path = ROOT):
    """Explain a result: what the provider wrote, what Relay observed, what nobody verified."""
    from . import companion_exchange as ex
    try:
        result = ex.load_result(_root(root), ident)
        goal = ex.load_package(_root(root), result["work"])["goal"]
    except (OSError, ValueError) as why:
        typer.echo(str(why), err=True)
        raise typer.Exit(1)
    typer.echo(ex.interpret(result, goal))


@tutor.command("second-opinion")
def tutor_second(ident: str, provider: str = typer.Option(None, "--provider"), root: Path = ROOT):
    """Prepare a NEW work package, linked to the original, asking another provider to check a result."""
    from . import companion_exchange as ex
    project = _root(root)
    try:
        result = ex.load_result(project, ident)
        goal = ex.load_package(project, result["work"])["goal"]
    except (OSError, ValueError) as why:
        typer.echo(str(why), err=True)
        raise typer.Exit(1)
    pkg = ex.review_package(project, result, goal)
    choice = _tutor().decide_provider("review", provider)
    typer.echo(ex.preview(pkg, choice["provider"]))
    typer.echo(("Provider adatto: " + choice["provider"] + f". Per inviare: relay companion tutor send {pkg['id']} --provider {choice['provider']}")
               if choice["provider"] else "Nessun provider adatto ora: " + choice["why"])


@app.command("voice")
def voice_status():
    """Voice state. The microphone is never open unless push-to-talk is running."""
    typer.echo(f"voice enabled: {core.config()['voice']}; speech provider: {voice.NullProvider.name} (none ships); microphone: closed")
