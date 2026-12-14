# Quick start

1. Install: see [INSTALLATION.md](INSTALLATION.md).
2. In your project: `relay init`. It records files and proposes risks and decisions it finds in comments and decision records.
3. Note what only you know:
   ```
   relay fact "The API needs the worker running" --file worker.py
   relay task "Add retries" --priority high
   relay decision "SQLite, not Postgres" --reason "single user" --alternative Postgres
   ```
4. Work, then `relay update`: it lists what changed and which notes to check. `relay confirm f1` once you have checked one.
5. Next session: `relay resume`.
6. Handing over: `relay share --summary "..."`, send `.relay/handoff.link`; the receiver runs `relay check <file>`.

To remove everything: `relay uninstall` (shows what it will delete), then `relay uninstall --yes`.
