# Relay Companion — adapters and extensions

## Built-in adapters

| Id | Level | Does | Verified by | Success path run for real? |
|---|---|---|---|---|
| `relay.status` | 0 | sessions, conflicts, stale facts, open tasks | (read only) | yes (CLI, 2026-12-18) |
| `relay.next_task` | 0 | current and high-priority tasks | (read only) | yes (tests) |
| `git.status` | 0 | `git status --short -b`, 10 s limit | exit code | yes (CLI) |
| `draft.write` | 2 | text into the companion's `drafts/` folder | read back and compared | yes (tests) |
| `clipboard.copy` | 3 | text to the clipboard (`clip`) | read back with `Get-Clipboard` | **no** (it would overwrite your clipboard; coded, not exercised) |
| `folder.open` | 3 | opens a project folder in Explorer | path exists | **no** (refusals tested; opening a window not exercised) |
| `file.open` | 3 | opens a project file of a safe type (`.md .txt .json .csv .log .png .jpg .jpeg .gif .pdf .svg`) | path exists | **no** (refusals tested, including .bat .ps1 .exe .lnk .py .js) |
| `note.create` | 3 | new file `.relay/companion-notes/<name>.md`, never overwrites | read back and compared | yes (tests and CLI) |
| `relay.checkpoint` | 4 | `relay checkpoint "<note>"` | exit code | yes (CLI, with approval) |

Typed rules that reach them (Italian and English): `status`, `cosa devo fare`, `git`, `copia ...`, `apri cartella ...`, `apri file ...`, `nota nome: testo`, `bozza ...`, `checkpoint ...`. Anything else is refused: no language model is configured.

## Development assistance (Stage 3), what actually exists

The companion tells you about conflicts, a session waiting for approval, stale facts, a failed verification and a new high-priority task, each with the evidence that triggered it; it can show status, the next task and `git status`, and save a checkpoint with your approval. It does **not** summarise diffs, run tests, write code, or read other agents' conversations.

## Extensions (Stage 8)

A manifest is a JSON file; `relay companion extension FILE` validates and installs it, `relay companion extension` lists every adapter.

```json
{"name": "demo", "version": "1",
 "adapters": [{"id": "demo.echo", "level": 1, "description": "Print a word",
               "argv": ["python", "-c", "print('{word}')"],
               "params": {"word": {"max": 20, "pattern": "[a-z]+"}}}]}
```

Refused: unknown keys (a manifest cannot carry settings or permissions); ids not starting with the extension name; excluded categories (purchase, payment, finance, external message, irreversible delete, password, permission change); a shell or script host as the program; placeholders that do not match the declared parameters; a parameter without a maximum length (1-200) and a pattern. The command runs without a shell, in the project folder, 30 s limit, only through the normal lifecycle: the ceiling, taint rule, stop flag and audit all apply. Level and ceiling work as for built-ins. A manifest edited by hand into something invalid is ignored at load time.

Not provided: adapters for calendar, email, browser, other apps, or code loaded into the companion process. Extensions are declarative on purpose; there is no plugin API that runs foreign code inside Relay.
