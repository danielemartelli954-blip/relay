# Workflow examples

## ChatGPT designs, Claude Code builds, ChatGPT reviews, Claude Code fixes

1. In ChatGPT, select the feature spec → Relay icon → project `shop`, send to Claude Code, tick **Ready to work
   on** → **Send to Relay**. (No extension: copy it, then `relay work paste --project . --to claude_code`.)
2. `relay work open <id> --launch`: Claude Code opens with the line to read the package; it works and reports.
3. `relay work review <id> --to chatgpt`: a review request (goal, criteria, the agent's report, the files that
   really changed) is on your clipboard. Paste it into ChatGPT.
4. Select ChatGPT's answer → Relay icon → **Review for a package** → **Attach review**.
   (Or `relay work feedback <id> "<review>" --from chatgpt`.)
5. `relay work rework <id> --use-review`: the review becomes corrections; the package is ready again for Claude
   Code, same id, with the history of both rounds.
6. After the second result: `relay work accept <id>`.

## Claude Code delegates a review to Codex

Claude Code (with Relay's MCP server) calls `relay_create_work_package` with `task_type: review` and
`preferred_provider: codex`. It arrives **incoming**: nothing happens until you look.

```
relay work list --status incoming
relay work open <id>                 # routes to Codex, approves it
```

Codex reads it, works, and submits `needs_review` with what it found. `relay work show <id>` shows it.

## A tool is not installed

```
relay work open <id> --to codex
```

says Codex is not on PATH and keeps the package **ready**. Route it elsewhere later (`relay work open <id> --to
claude_code`) or install Codex; nothing is lost.

## Between computers or people

```
relay work export <id> --output orders-export.relaywork.json
relay work import orders-export.relaywork.json      # on the other side
```

The bundle carries the package, its results and history. It arrives **incoming** and unapproved, without the
sender's folder path; the receiver decides.

## Scripts and status bars

```
relay work list --json
relay work summary                   # counts, what is in progress, what needs you
relay work events --since 120        # new events as JSON lines
```
