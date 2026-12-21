# Relay Companion — action lifecycle

Every action goes through the same six steps. Each step is one line in `audit.jsonl`.

```
REQUEST -> PLAN -> PERMISSION CHECK -> EXECUTE -> VERIFY -> REPORT
```

| Step | What happens | Audit kind |
|---|---|---|
| Request | The typed sentence (first 200 characters) is recorded with whether it used untrusted text. | `request` |
| Plan | `route()` turns it into adapters and parameters, or refuses. Parameters are validated. | `plan` |
| Permission check | Level against ceiling; approval needed for level 4 and for tainted plans at level 2+. Waiting plans are stored in `pending.json`. | `permission` / `awaiting_approval` / `refused` |
| Execute | Steps run in order; the stop flag is read before each one. | `execute`, or `stopped` |
| Verify | The adapter checks the result (file exists with the same content, clipboard reads back, command exit code 0). An unverified result is reported as failed, never as done. | `verify` |
| Report | Status `done`, `awaiting_approval`, `refused`, `stopped` or `failed`, with the reason. | `report` |

Other audit kinds: `config`, `approved`, `rejected`, `stop`, `resume`, `suggestion`, `suggestion_accepted|dismissed`, `mute`, `intent_added|done`, `extension_installed`, `voice_start|stop|timeout`.

## The log

- File: `audit.jsonl` in the settings folder. One JSON object per line: time, kind, actor (`companion` or `user`), action id, a small detail, hash of the previous line, own hash.
- `relay companion audit` shows the last entries; `audit --verify` recomputes the chain and says where it breaks.
- It detects an edited or removed line in the middle. It does **not** detect deletion of the last lines or of the whole file, and anyone who can write the file can rebuild the chain. It is an honesty aid, not tamper-proof evidence.
- No file contents, clipboard text or window titles are stored: only adapter names, levels, statuses and short evidence fields.

## Reversibility

`note.create` and `draft.write` create new files you can delete; nothing is overwritten. The checkpoint is a normal Relay checkpoint. Opening something cannot be undone, which is why only folders and safe types qualify. There is no "undo" command in this build.
