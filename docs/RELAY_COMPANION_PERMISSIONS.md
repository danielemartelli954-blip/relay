# Relay Companion — permissions

## Levels

| Level | Name | What the companion may do |
|---|---|---|
| 0 | Observe | Read Relay state, `git status`. Changes nothing. |
| 1 | Suggest | Tell you something, with the evidence. |
| 2 | Prepare | Write a draft in its own folder. Nothing leaves it. |
| 3 | Execute, low risk | Copy to the clipboard; open a project folder or a safe-type file; create a **new** note inside `.relay/companion-notes`. |
| 4 | Human approval | Save a Relay checkpoint. Each one waits for `relay companion approve <id>`. |

**Your ceiling** is the highest level an action may have. Default: **2**. An action above it is refused with the command to raise it. Only you change it, with `relay companion ceiling N`; the change is audited (`actor: user`). Level 4 actions still need approval one by one even at ceiling 4.

## Never available

Purchases and payments, finance, messages to other people, irreversible deletion, password handling, and changing permissions. These words cannot be registered as an action or in an extension (`category_excluded`; tested). There is no adapter that sends anything out.

## Rules enforced in code (each has a test in `tests/companion/test_core.py`)

1. An action above the ceiling is refused; nothing runs.
2. No action or extension can change the ceiling: there is no adapter for it, manifests with unknown keys are rejected, and the word is in the excluded list.
3. A plan that used **untrusted text** (web, email, document, file content) is `tainted`: it may only read on its own; anything at level 2 or above waits for your approval, even within the ceiling.
4. Parameters are checked: exact names, text type, length, optional pattern. Paths must resolve inside the project (`..`, absolute paths elsewhere and link tricks are refused); notes use "create only", never overwrite; programs and scripts (`.exe .bat .ps1 .lnk .py .js ...`) are never opened, only a short list of document and image types.
5. The stop button (`relay companion halt`, also in the mascot panel) is read before **every step**; a running plan stops before its next step. `resume` clears it.
6. Every step is written to the audit log; see [ACTIONS](RELAY_COMPANION_ACTIONS.md).

## Honest limits

- This is not a sandbox. A program already running as you can edit the settings folder, call `relay companion ceiling 4` or `approve` itself. Approval protects against the companion acting by itself, and against mistakes and prompt injection that reach it through text; it does not protect against another program on your account.
- A pending action is approved by id, from the command line or the panel. The panel's id field is a prototype, not a polished dialog.
- Extensions run a fixed command you declared; the command itself can do whatever that program does. Review a manifest before installing it.
- `Untrusted.flags()` is a hint for people, not a filter; a clever text can pass it. The protection is the taint rule, not the hint.
