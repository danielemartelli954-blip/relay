# Upgrading Relay

Relay is not on PyPI yet. You upgrade by running the installer again; each project's memory in `.relay/` stays where it is.

## Before you upgrade

In each project you care about, make a backup. It takes a second and is the only way back if something goes wrong:

```
relay backup
```

It prints the path of the copy (by default in `.relay/backups/`). Copy it out of the project if you want it to survive `relay uninstall`.

## Upgrade

Run the same command you installed with:

| You installed with | Upgrade with |
|---|---|
| `install.py` | `py install.py` (Windows) or `python3 install.py` (macOS, Linux), with a fresh copy of install.py |
| pipx | `pipx install --force "project-relay @ https://github.com/danielemartelli954-blip/relay/archive/refs/heads/main.zip"` |
| uv | `uv tool install --reinstall "project-relay @ https://github.com/danielemartelli954-blip/relay/archive/refs/heads/main.zip"` |

Then check:

```
relay --version
relay doctor --full      # in a project
```

`relay doctor` also tells you if an older copy of `relay` comes first on PATH.

## What happens to existing projects

- The state format has one version number (`PRAGMA user_version`, currently 1). Every release so far kept it at 1: new fields were added with defaults, so a project written by an older Relay opens unchanged, and nothing is rewritten until you run a command that saves.
- If a project was written by a **newer** Relay than the one you run, Relay refuses to touch it and says `this state was written by a newer Relay: update Relay`. It never downgrades a file.
- An older Relay that opens a project written by a newer one with the same format version ignores the fields it does not know. Checked for 0.4.0 reading state written by the current code (see the upgrade check in [RELEASE_CHECKLIST.md](RELEASE_CHECKLIST.md)).
- From 0.6.0, `relay share` and `relay handoff` write handoff format 1.1, which adds the next step and failed attempts. Relay 0.5.0 still reads these files and ignores the new fields.
- From 0.5.0, Relay reads project memory only if it was set up on this computer. After you copy or move a project, or when one arrives in a download, run `relay init --trust` there once.
- `.relay/coord.db` (coordination between live sessions) holds no memory. If a release ever changes it incompatibly, the release notes will say to stop all sessions first.

## If the upgrade goes wrong

1. Go back to the previous version: install it again with its archive URL, for example
   `py install.py --source "https://github.com/danielemartelli954-blip/relay/archive/<commit>.zip"`.
2. If a project's state is damaged: `relay restore <backup> --yes`. Restore always keeps a copy of the state it replaces in
   `.relay/backups/before-restore-*.db`, so it cannot make things worse.
3. Still stuck: `relay support`, then open an issue with the report attached. See [TROUBLESHOOTING.md](TROUBLESHOOTING.md).

## Release notes

Every change that affects stored data or commands is listed in [CHANGELOG.md](../CHANGELOG.md).
