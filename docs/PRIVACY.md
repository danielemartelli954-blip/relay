# Privacy

- **Network:** Relay's code makes no requests. It runs `git` for local, read-only commands (`ls-files`, `log`, `diff`, `rev-parse`).
- **Storage:** `.relay/` in the project (git-ignored), and a list of trusted project paths in `~/.relay-home/`.
- **Writes outside `.relay/`:** only when you ask: git hooks (`--write`), `AGENTS.md` (`--write`), the Codex skill (`--write`), mesh migrations (`--write`).
- **Secrets:** `.env*`, common key and credential files are not read. Some token patterns are masked. Not a secret scanner.
- **Execution:** project files are read and parsed, never run.
- **What leaves your computer:** nothing through Relay. What your coding agent reads is sent to its provider under that provider's terms.
