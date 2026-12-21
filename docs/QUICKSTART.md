# Quick start

1. Install: see [INSTALLATION.md](INSTALLATION.md).
2. In your project: `relay init`. It records files and proposes risks and decisions it finds in comments and decision records.
3. Note what only you know:
   ```
   relay fact "The API needs the worker running" --file worker.py
   relay task "Add retries" --priority high
   relay decision "SQLite, not Postgres" --reason "single user" --alternative Postgres
   ```
4. Work, then `relay save "where things stand"`: it lists what changed, which notes to check, and saves a checkpoint.
   `relay confirm f1` once you have checked a note. (`relay update` lists changes without saving a checkpoint.)
5. Next session: `relay resume`. Commands work from any folder inside a project you set up on this computer.
6. Handing over: `relay share --summary "..."`, send `.relay/handoff.link`; the receiver runs `relay check <file>`.

To remove everything: `relay uninstall` (shows what it will delete), then `relay uninstall --yes`.

## Move work between AI tools

7. A spec from ChatGPT, a task for Claude Code, a review from Codex:
   ```
   relay work create "Add CSV export" --goal "Users download orders as CSV" --accept "orders.csv downloads" --project . --to claude_code
   relay work open <id>          # approves it (you) and gives the one line to paste in the tool
   relay work show <id>          # after the tool reported: its result and the files that really changed
   relay work accept <id>        # or: relay work rework <id> --corrections "..."
   ```
   Step by step: [guides/FIRST_WORK_PACKAGE.md](guides/FIRST_WORK_PACKAGE.md).
