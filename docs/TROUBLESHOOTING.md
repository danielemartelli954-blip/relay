# Troubleshooting

Start with `relay doctor`. Installation problems (Python, pip, PATH, proxies, Claude Code not finding relay, and more) each have a section in [INSTALLATION.md](INSTALLATION.md#if-something-goes-wrong).

| Message | What to do |
|---|---|
| `relay` not found | add the environment's Scripts or bin folder to PATH |
| not initialized | `relay init` in the project root |
| the state is damaged | `relay restore <backup> --yes`, or `relay uninstall --yes` then `relay init` |
| cannot use the state right now | another Relay process is writing; try again |
| Hooks show nothing | hooks only speak in projects you initialized on this machine |
| Too many `drift` findings | library functions your code never calls are reported too |
