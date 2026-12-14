# Autopilot

```
relay autopilot run                     # watch this folder, Ctrl+C to stop
relay autopilot install-hooks           # preview; --write installs, --remove takes out
relay autopilot config                  # creates .relay/config.toml
relay autopilot status
relay autopilot logs
```

It updates file hashes and stale notes, and rewrites `handoff.link` if you made one. It never calls a model, uses the network,
runs tests or writes to Git history. It only runs while you keep it running (or from the two git hooks).
Set `enabled = false` in the config to turn it off.
