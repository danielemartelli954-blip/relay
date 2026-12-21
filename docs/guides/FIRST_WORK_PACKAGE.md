# Your first work package

Ten minutes. You need Relay installed and one AI coding tool (Claude Code here; Codex works the same way).

## 1. Create it

From a spec you copied (ChatGPT, a document, an issue):

```
relay work paste --project . --to claude_code
```

or from scratch:

```
relay work create "Add CSV export to orders" --goal "Users download their orders as CSV" --accept "Clicking Export downloads orders.csv" --project . --to claude_code
```

```
Created: 11ac12ef "Add CSV export to orders" (incoming)
  found 1 criteria
  next: relay work open 11ac12ef --to claude_code
```

A pasted spec is kept whole, as imported text, and Relay pulls the title, goal, criteria, constraints and scope
out of its headings and lists. No AI is called.

## 2. Hand it over

```
relay work open 11ac12ef
```

```
11ac12ef -> Claude Code (ready)
Give this to Claude Code:

  Work on Relay work package 11ac12ef ("Add CSV export to orders"). Read it with: relay work show 11ac12ef --for-agent . Follow its goal, criteria and permissions, then report with relay work result 11ac12ef. You are Claude Code.
```

Running `open` yourself, in your terminal, approves the package: an agent may now work on it with its permissions
(read and change files; no commands, network, commit or push unless you allow them). The line is on your
clipboard; paste it into Claude Code. `--launch` opens Claude Code in a new terminal instead. If Claude Code has
Relay's MCP server ([../integrations/MCP.md](../integrations/MCP.md)), you can also just say "check my Relay inbox".

## 3. Let it work

Claude Code reads the brief, runs `relay work start`, works, and reports with `relay work result`. When it starts,
Relay records the project's file hashes.

## 4. Look at the result

```
relay work show 11ac12ef
```

The result section shows **what the agent reported** and, separately, **the files that really changed**, plus any
file it claimed but did not change. Tests are listed as the agent reported them: Relay did not run them.

## 5. Decide

```
relay work accept 11ac12ef
relay work rework 11ac12ef --corrections "Empty orders must give an empty file, not an error"
```

Rework sends the same package back, with your corrections on top of the brief. For a second opinion first:
`relay work review 11ac12ef --to chatgpt` (see [WORKFLOW_EXAMPLES.md](WORKFLOW_EXAMPLES.md)).

The dashboard (`relay dashboard`, page **Work between tools**) shows the same inbox with Approve, Accept and Rework
buttons.
