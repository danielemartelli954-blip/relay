# Installation

Relay is not on PyPI yet. Get a copy of the repository (`git clone https://github.com/danielemartelli954-blip/relay`), then open a terminal in its folder.
Only the Windows steps have been run by hand; automated tests pass on all three systems.

| System | Commands |
|---|---|
| Windows | `py -m venv .venv` then `.venv\\Scripts\\pip install .` |
| macOS, Linux | `python3 -m venv .venv` then `.venv/bin/pip install .` |

Put that environment's `Scripts` (or `bin`) folder on your PATH: hooks and skills call `relay` by name.
`uv tool install .` and `pipx install .` should work from the same folder and handle PATH for you; they have not been tried here.

Check with `relay doctor`.

## Update
Pull the new files, run the same install command again, then `relay doctor`. Existing `.relay/` state is kept; `relay backup` first if you like.

## Uninstall
In each project `relay uninstall --yes`, then `pip uninstall project-relay`.
