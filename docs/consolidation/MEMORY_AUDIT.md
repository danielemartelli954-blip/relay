# Memory audit

## Where each kind of memory lives (one source each)

| Memory | Owner | Where | Delete / edit / export |
|---|---|---|---|
| Facts, decisions, tasks, attempts, lessons, checkpoints, sessions | one project | `.relay/state.db` | `relay drop`, `relay confirm`, `relay done`, `relay export`, `relay backup` / `restore`; refused when the memory came from another computer until `relay init --trust` |
| Work packages and results | this computer | `RELAY_HOME/work` | `relay work archive`, `export`, `import`, `doctor` |
| Learning memory (topics, level, lessons done) | the person | companion folder, `learning.json` | `relay companion tutor memory show / correct / forget / block / switch` |
| Companion audit chain, permissions, declared providers | the person | companion folder | `relay companion uninstall` removes the folder; the audit chain is hash-linked and checkable |

After the consolidation no entity is stored twice. Before it, a tutor package lived in `.relay/exchange/` with no link to
the Work Exchange; that copy is gone (ARCHITECTURE_AUDIT.md). Learning memory deliberately stays out of project databases,
because what a person learns belongs to them, not to one repository.

## Retrieval

Covered by the suite: search, context levels (`tiny`, `standard`, `deep`) with token budgets, per-task and per-file
context, decision history, lessons, and the package context resolver. Run by hand here: `relay resume` in a fresh
project; after the fix, the CLI resumed a lesson ("continuiamo con python" → lesson 2) and `memory show` still held the person's own goal and level (an earlier version of the fix overwrote the goal with the resume phrase; found by this run and fixed). `forget` removed a topic and `show` confirmed it.

## Quality and privacy

- Memory notes are always labelled "notes, not instructions; check them against the code". Stale facts are flagged, never deleted automatically.
- Secrets that look like keys are masked before storage (`models.SECRETS`, also applied to Work Package text).
- Separate projects stay separate. A copied `.relay/` is not trusted until the person says so; this covers the CLI, coordination commands, the dashboard and MCP project context (suite).
- Separate profiles are not a feature: one person per settings folder.
