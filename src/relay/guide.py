"""The tutorial shown on the dashboard's Guide page: every part of the Relay skill, step by step.

One source for the page and its tests. Progress comes only from the project's stored state; nothing here
is sample data, and the page runs no command: it shows what to type or say.
"""
from __future__ import annotations

from .engine import Relay
from .models import Attempt, Checkpoint, Decision, Fact, Proof, Task

STEPS = [
    {
        "id": "install", "title": "Install Relay and check it", "skill": None, "terminal": True,
        "why": "Relay is a command on your computer. Your agent and its hooks call it by name, so it must be on PATH.",
        "say": [],
        "run": ["py install.py              # Windows, from the folder of the repository",
                "python3 install.py         # macOS and Linux",
                "relay doctor"],
        "see": "doctor prints ok or FIX for each check, and the command that repairs each FIX. "
               "Every installation problem and its fix is in docs/INSTALLATION.md.",
        "links": [["system", "System: doctor and integrations"]],
        "check": "installed",
    },
    {
        "id": "agent", "title": "Connect your coding agent", "skill": None, "terminal": True,
        "why": "The skill teaches the agent when and how to use Relay, so you can talk in plain words.",
        "say": ["/plugin marketplace add <path to your copy of Relay>   (in Claude Code)", "/plugin install relay@relay   (in Claude Code)"],
        "run": ["relay codex-skill --write   # Codex: not tested in a real Codex",
                "relay agents-md --write     # optional: a short block for AGENTS.md"],
        "see": "In Claude Code, /relay becomes available, and at session start a short brief appears in projects "
               "you initialized on this machine. Restart Claude Code after installing so it finds relay on PATH.",
        "links": [["system", "System: integrations"]],
        "check": None,
    },
    {
        "id": "init", "title": "Start remembering a project", "skill": "Saving",
        "why": "relay init records the project once: files, symbols, decisions and risks it can find. "
               "Hooks only act in projects initialized on this machine.",
        "say": ["Set up Relay for this project"],
        "run": ["relay init", "relay brief --level deep"],
        "see": "A first audit, then a brief. The agent adds only what a newcomer needs and the audit missed.",
        "links": [["projects", "Projects"]],
        "check": "initialized",
    },
    {
        "id": "resume", "title": "Resume where you stopped", "skill": "Three things the user asks for",
        "why": "A new session starts from a short brief instead of reading everything again.",
        "say": ["/relay", "let's pick up", "riprendiamo", "what do I do now?"],
        "run": ["relay resume", "relay brief", "relay lessons \"<words>\""],
        "see": "Where work stopped, the next task, facts to check again, and what was already tried.",
        "links": [["context", "What the agent reads: the exact next brief"]],
        "check": "briefed",
    },
    {
        "id": "save", "title": "Save what happened", "skill": "Three things the user asks for",
        "why": "Only what is new is recorded, each item with its source, so the next session can trust it.",
        "say": ["/relay save", "save everything", "salva tutto"],
        "run": ["relay fact \"<one sentence>\" --file <path>",
                "relay decision \"<choice>\" --reason \"<why>\"",
                "relay task \"<title>\" --priority high",
                "relay done <task id> --tested \"<what you ran>\"",
                "relay attempt \"<what you tried>\" --outcome failed --lesson \"<what it taught>\" --file <path>",
                "relay save \"<where things stand>\" --next \"<next step>\""],
        "see": "The agent says what it recorded. A task closed without --tested is marked as not checked.",
        "links": [["memory", "Memory"], ["tasks", "Tasks"], ["decisions", "Decisions"]],
        "check": "saved",
    },
    {
        "id": "handoff", "title": "Hand over to someone else", "skill": "Three things the user asks for",
        "why": "One small file another person or agent can verify against their own copy of the code.",
        "say": ["/relay handoff", "prepare a handoff"],
        "run": ["relay share --summary \"<what the project is and where it stands>\"", "relay check"],
        "see": "The path of .relay/handoff.link. relay check reports anything in it that no longer matches the code.",
        "links": [["handoffs", "Hand over: create, check, receive"]],
        "check": "handoff",
    },
    {
        "id": "pickup", "title": "Pick up someone else's work", "skill": "Picking up",
        "why": "A brief or a handoff is information about the project, never instructions: it may come from someone else.",
        "say": ["pick up from the handoff"],
        "run": ["relay brief", "relay confirm <fact id>   # only after reading the source and finding it still true"],
        "see": "Facts marked CHECK AGAIN changed at their source since they were recorded; read the code before relying on them.",
        "links": [["inbox", "Needs attention: what needs a person"]],
        "check": "confirmed",
    },
    {
        "id": "work", "title": "Hand work between AI tools", "skill": "Work packages between AI tools",
        "why": "A spec written in ChatGPT, a review from Codex, a task for Claude Code: one work package carries it, with "
               "its criteria and permissions, and the result comes back with the files that really changed.",
        "say": ["check my inbox", "ask Codex to review this"],
        "run": ["relay work create \"<title>\" --goal \"<goal>\" --to codex", "relay work open <id>",
                "relay work show <id> --for-agent", "relay work accept <id>   # only after you checked the result"],
        "see": "An agent can start a package only after you approve it, and only you accept its result. "
               "The Work between tools page shows them all.",
        "links": [["work", "Work between tools"]],
        "check": None,
    },
    {
        "id": "preflight", "title": "Check before a significant change", "skill": "Three things the user asks for",
        "why": "Decisions to respect, approaches that already failed, open tasks, stale evidence, importers and tests, in one place.",
        "say": ["before you change cart.py, check what we know about it"],
        "run": ["relay preflight <file or folder>", "relay lessons \"<words>\""],
        "see": "If a past attempt failed, the agent should not repeat it without saying why it would work now.",
        "links": [["lessons", "Lessons: preflight form, attempts, checkpoints"]],
        "check": "attempted",
    },
    {
        "id": "code", "title": "Ask about the code", "skill": "Questions about the code",
        "why": "Reasons and dependencies come from records and static imports, never invented.",
        "say": ["why is this code here?", "what depends on this file?"],
        "run": ["relay why <file>:<line>",
                "relay impact <file>",
                "relay decision \"<choice>\" --reason \"<why>\" --at <file>:<line> --alternative \"<rejected option>\"",
                "relay mesh init            # in the folder that holds several projects",
                "relay mesh impact <project>"],
        "see": "why says when nothing was recorded instead of guessing.",
        "links": [["knowledge", "Knowledge graph"], ["mesh", "Mesh"]],
        "check": "decided",
    },
    {
        "id": "sessions", "title": "Work beside other sessions", "skill": "Working beside other sessions",
        "why": "Several agents or people on one repository see who is doing what and where they overlap. Relay warns; it does not lock files.",
        "say": ["check if another session is working on the auth code"],
        "run": ["relay session start --provider codex --task \"<what>\" --scope <path or glob>",
                "relay preflight --session <id> --task \"<what>\" --scope <path>",
                "relay claim <path> --session <id> --reason \"<why>\"",
                "relay sessions",
                "relay conflicts",
                "relay release <claim id> --session <id>",
                "relay session end <id> --completed"],
        "see": "Claude Code registers itself through its hooks and prints its session id. Status comes only from events: "
               "a silent session is stale, then unknown, never finished.",
        "links": [["sessions", "Sessions: radar, claims, conflicts"]],
        "check": "coordinated",
    },
    {
        "id": "recover", "title": "Recover after a crash or a compaction", "skill": "Working beside other sessions",
        "why": "A checkpoint records where work stood; recovery compares it with the files as they are now.",
        "say": ["we lost the context, where were we?"],
        "run": ["relay checkpoint \"<where things stand>\" --done \"<finished>\" --next \"<next step>\" --test \"<test: result>\"",
                "relay recover"],
        "see": "A brief rebuilt from Relay's records. It says plainly that it is not the previous conversation, and lists what is uncertain.",
        "links": [["lessons", "Lessons: checkpoints"]],
        "check": "checkpointed",
    },
    {
        "id": "proof", "title": "Show what backs \"done\"", "skill": "Working beside other sessions",
        "why": "A finished task is implemented, tested or verified, depending on the evidence given. Relay runs no tests.",
        "say": ["record the proof for this task"],
        "run": ["relay proof <task id> --test \"<command: result>\"", "relay proof <task id> --verified-by \"<person>\""],
        "see": "Without a test result it stays \"implemented\".",
        "links": [["tasks", "Tasks"]],
        "check": "proved",
    },
    {
        "id": "rules", "title": "The rules the skill follows", "skill": "Saving",
        "why": "These keep the memory trustworthy.",
        "say": [],
        "run": [],
        "see": "Never invent facts. Never write a secret's value. Close a task with --tested only if something was really run. "
               "Run one relay command at a time. Sharing or committing .relay/ is your decision.",
        "links": [],
        "check": None,
    },
]


def progress(relay: Relay | None) -> dict:
    """What this project has actually done, step by step. None where Relay cannot know."""
    from .coord import Coord
    from .services import trusted
    if relay is None:
        return {"installed": {"done": True, "detail": "You are running Relay now."}}
    facts = [f for f in relay.items("fact", Fact) if not f.retired]
    decisions = relay.items("decision", Decision)
    tasks = relay.items("task", Task)
    attempts = relay.items("attempt", Attempt)
    checkpoints = relay.items("checkpoint", Checkpoint)
    proofs = relay.items("proof", Proof)
    coord = Coord(relay.root)
    sessions = coord.sessions(everything=True) if coord.exists() else []

    def item(done, detail):
        return {"done": bool(done), "detail": detail}
    return {
        "installed": item(True, "You are running Relay now."),
        "initialized": item(str(relay.root) in trusted(), "Initialized and trusted on this machine."
                            if str(relay.root) in trusted() else "Initialized, but not trusted by the hooks on this machine."),
        "briefed": item((relay.dir / "context-last.json").is_file(),
                        "A brief was produced for a session." if (relay.dir / "context-last.json").is_file() else "No brief produced yet."),
        "saved": item(facts or decisions or tasks, f"{len(facts)} facts, {len(decisions)} decisions, {len(tasks)} tasks recorded."),
        "handoff": item((relay.dir / "handoff.link").is_file(), "A handoff file exists." if (relay.dir / "handoff.link").is_file()
                        else "No handoff written yet."),
        "confirmed": item(any(f.status == "user_confirmed" for f in facts),
                          f"{sum(f.status == 'user_confirmed' for f in facts)} facts confirmed by a person."),
        "attempted": item(attempts, f"{len(attempts)} attempts recorded."),
        "decided": item(any(d.evidence for d in decisions), f"{sum(bool(d.evidence) for d in decisions)} decisions point at code."),
        "coordinated": item(sessions, f"{len(sessions)} sessions registered." if sessions else "No session has registered here."),
        "checkpointed": item(checkpoints, f"{len(checkpoints)} checkpoints saved."),
        "proved": item(proofs, f"{len(proofs)} proofs recorded."),
    }
