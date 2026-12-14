# Claude Code

Install the CLI first ([INSTALLATION.md](INSTALLATION.md)), then add this repository as a plugin marketplace:

```
/plugin marketplace add <path to your copy>
/plugin install relay@relay
```

Without a local copy, the first line can be `/plugin marketplace add danielemartelli954-blip/relay` (not tried yet).

- `/relay` or "save where we are": the skill records what is new and writes a handoff.
- Session start: a short brief, only in projects where you ran `relay init` on this machine.
- Session end: the state is updated. Neither hook calls a model on its own.

Tested with `claude -p`: both hooks, and the skill with an earlier version of its instructions.
