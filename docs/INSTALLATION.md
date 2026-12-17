# Installation

Relay is a command-line program written in Python. It is not on PyPI yet; you install it from this repository.
Every problem we know of is listed under [If something goes wrong](#if-something-goes-wrong), with its fix.

## The short way

You need **Python 3.11 or newer**. Check first:

| | Windows (PowerShell) | macOS | Linux |
|---|---|---|---|
| 1. Check Python | `py --version` | `python3 --version` | `python3 --version` |
| 2. Get the installer | `Invoke-WebRequest https://raw.githubusercontent.com/danielemartelli954-blip/relay/main/install.py -OutFile install.py` | `curl -fsSL https://raw.githubusercontent.com/danielemartelli954-blip/relay/main/install.py -o install.py` | same as macOS |
| 3. Install | `py install.py --add-to-path` | `python3 install.py --add-to-path` | `python3 install.py --add-to-path` |
| 4. Check | open a **new** terminal, then `relay doctor` | same | same |

If step 1 fails or shows a version below 3.11, see [Python is not found](#python-is-not-found) or [Python is too old](#python-is-too-old).
If you already have a copy of the repository (a `git clone` or the downloaded ZIP), skip step 2 and run step 3 inside that folder.

Then **restart Claude Code or your editor**, so its hooks find `relay`, and continue with [Claude Code and Codex](#claude-code-and-codex).

## What install.py does

It only uses Python's standard library, never uses `sudo`, and installs for your user only.

1. Checks the Python version and says what to install if it is too old.
2. Installs Relay with **pipx** if you have it, else with **uv**, else in a private environment; if one fails it tries the next
   (`%LOCALAPPDATA%\relay\venv` on Windows, `~/.local/share/relay/venv` elsewhere, linked as `~/.local/bin/relay`).
   Choose with `--method pipx|uv|venv`.
3. Installs from the folder it is in when that is a copy of the repository, otherwise from GitHub's archive of the
   main branch (no git needed). `--source` picks something else.
4. Runs `relay --version` to prove it starts, then tells you whether `relay` is on PATH.
   With `--add-to-path` it adds the folder for you: the user PATH in the Windows registry, or one marked line in `~/.bashrc`, `~/.zshrc`, or fish's settings.
5. If pip fails, it reads pip's output and points to the matching section below.

`--dry-run` shows the commands without running them. `--uninstall` removes what it installed.

## Other ways

| Tool | Command |
|---|---|
| pipx | `pipx install "project-relay @ https://github.com/danielemartelli954-blip/relay/archive/refs/heads/main.zip"` |
| uv | `uv tool install "project-relay @ https://github.com/danielemartelli954-blip/relay/archive/refs/heads/main.zip"` |
| From a copy of the repository | `pipx install .` or `uv tool install .` |
| Plain pip, inside a virtual environment you manage | `python -m pip install .` |

pipx and uv put `relay` in their own folder; `pipx ensurepath` or `uv tool update-shell` adds it to PATH.
Do not use `sudo pip install`: see [Permission denied](#permission-denied).

The `install` job in this repository's CI runs install.py with each of its three methods, then `relay doctor` and `relay init`, on Windows, macOS (Intel) and Ubuntu.

## Update

Run the same install command again (`py install.py` / `python3 install.py`, or `pipx install --force ...`, or
`uv tool install --reinstall ...`). Then `relay --version` and `relay doctor`. Project memory in each `.relay/` folder is kept.

## Uninstall

In each project where you want to remove Relay's memory: `relay uninstall --yes`. Then remove the program:
`py install.py --uninstall` (or `python3 install.py --uninstall`), or `pipx uninstall project-relay`, or `uv tool uninstall project-relay`.
If you added Relay's folder to PATH, remove that entry (install.py marks its line with `# added by Relay's install.py`).

## Claude Code and Codex

- **Claude Code:** `/plugin marketplace add <path to your copy of the repository>`, then `/plugin install relay@relay`. Details: [CLAUDE_CODE.md](CLAUDE_CODE.md).
- **Codex:** `relay codex-skill --write`, then restart Codex. Never tested in a real Codex. Details: [CODEX.md](CODEX.md).
- **Then, in a project:** `relay init`, and `relay dashboard` for the local web view. Its Guide page walks through everything.

## If something goes wrong

First read the last lines the installer printed, then run `relay doctor` if `relay` starts at all: it prints `FIX` with the
command that repairs each problem. Each entry below says where its message text comes from: **reproduced** (run on a real
machine while writing this guide), **from pip or Python's source**, or **described** (we did not reproduce it; the symptom is described).

### Python is not found

- **Windows.** Typing `python` opens the Microsoft Store, or prints a message (in your language) saying Python was not found
  and pointing to the Store; the exit code is non-zero. (Reproduced. That `python` is a Windows shortcut, not Python.)
  Install Python from https://www.python.org/downloads/ and tick **Add python.exe to PATH**, or run `winget install Python.Python.3.13`.
  Then use `py` (the Python launcher), which works even when `python` does not. To silence the shortcut:
  Settings > Apps > Advanced app settings > App execution aliases, turn off `python.exe` and `python3.exe`.
- **macOS.** `python3` may offer to install the Command Line Tools (described). Accept, or install Python with `brew install python@3.13` or from python.org.
- **Linux.** Use your package manager, for example `sudo apt install python3 python3-venv` or `sudo dnf install python3`.

### Python is too old

pip prints (reproduced): `ERROR: Package 'project-relay' requires a different Python: 3.10.0 not in '>=3.11'`.
install.py says it before pip runs. Install 3.11 or newer next to the old one (do not remove the system Python on Linux or macOS),
then run the installer with it: `py -3.13 install.py`, `python3.13 install.py`, or `python3.12 install.py`.
If your distribution offers no newer Python package, use `uv`, which can fetch its own Python:
`uv tool install --python 3.13 "project-relay @ https://github.com/danielemartelli954-blip/relay/archive/refs/heads/main.zip"`.

### Several Pythons, and pip installs into the wrong one

Described. `pip install` worked but `relay` is missing, or an old `relay` runs. `pip` may belong to a different Python than `python`.
Always run pip through the Python you mean: `py -m pip ...` or `python3 -m pip ...`. install.py does this for you.

### externally-managed-environment

pip refuses with `error: externally-managed-environment` (from pip; the rule is PEP 668) on recent Debian, Ubuntu, Fedora and Homebrew Python.
It protects the system's own Python. install.py never installs into that Python; if you saw this while using pip yourself, use install.py, pipx or uv instead.
Do not pass `--break-system-packages`.

### No venv module

On Debian and Ubuntu the venv module is a separate package; Python's message says `ensurepip is not available` (from CPython's venv module)
and names the package. Install it, matching your version: `sudo apt install python3-venv` or `sudo apt install python3.12-venv`.
Or install pipx (`sudo apt install pipx`) and run install.py again: it will use pipx.

### No matching package

pip says it `Could not find a version that satisfies` a requirement (from pip). Usually an unsupported Python (for example a pre-release 3.15)
or an unusual platform. Ready-made packages for every dependency exist for Python 3.11 to 3.14 on Windows (x64 and ARM64),
macOS (Intel and Apple Silicon) and Linux with glibc (x86-64 and ARM64), checked on PyPI on 2026-12-16. Use one of those Python versions.

### A compiler is needed

Described. pip starts building a dependency from source and fails, mentioning `Microsoft Visual C++` on Windows or `gcc` / `cc` elsewhere.
That only happens when no ready-made package fits, see [No matching package](#no-matching-package). On Alpine Linux (musl),
`watchdog` has no ready-made package: `apk add build-base python3-dev` first. On macOS: `xcode-select --install`.
On Windows, rather than installing Build Tools, use a standard Python from python.org.

### Permission denied

Described. pip cannot write to a system folder. Do not use `sudo pip` or an administrator terminal: it mixes Relay into the system's Python
and can break system tools. install.py, pipx and uv install for your user only. If your home folder itself is not writable, ask your administrator,
or set `--dir` to a folder you own.

### Conda environments

Described. Inside an activated conda environment, `python -m pip install .` works, but `relay` then exists only while that environment is active,
so Claude Code's hooks will not find it. Prefer install.py with a Python from python.org, or pipx.

### pipx refuses its folder

Recent pipx versions refuse to save their records when another account can change pipx's folder. The message starts with
`Cannot save pipx metadata for project-relay` (seen on GitHub's Ubuntu and macOS runners, where pipx's folder is shared).
install.py then tries uv, then its own environment, by itself. To fix pipx itself, follow what its message says: remove group and
other write access from the folder it names, or set `PIPX_HOME` and `PIPX_BIN_DIR` to folders only you can change. Or use `--method venv`.

### Network problems

Described. Messages contain `CERTIFICATE_VERIFY_FAILED`, `ProxyError`, `Failed to establish a new connection`, or a timeout.
- **Company proxy:** set it before installing. PowerShell: `$env:HTTPS_PROXY = "http://proxy.example:8080"`. macOS and Linux: `export HTTPS_PROXY=http://proxy.example:8080`.
- **Certificate errors** (a proxy or antivirus inspecting HTTPS): ask IT for the company's root certificate file, then `$env:PIP_CERT = "C:\path\company.pem"` or `export PIP_CERT=/path/company.pem`. Avoid turning verification off.
- **GitHub blocked:** download the repository ZIP another way, unpack it, and run install.py inside the folder: only pypi.org is then needed.
- **No internet at all:** on a connected machine with the same system and Python version, run `python -m pip wheel . -w wheels` in the repository folder,
  copy the `wheels` folder, then `python -m pip install --no-index --find-links wheels project-relay` inside a virtual environment.

### git is not found

pip prints (reproduced): `ERROR: Cannot find command 'git' - do you have 'git' installed and in your PATH?`. You used a `git+https://` address.
Use the ZIP address instead (what install.py does), or install git (`winget install Git.Git`, `xcode-select --install`, `sudo apt install git`).
Relay itself runs without git, with less history.

### relay is not found after installing

- PowerShell (reproduced) reports that the term `relay` is not recognized, with `CommandNotFoundException`. bash prints `relay: command not found` (reproduced); zsh and fish say the same in their words.
- pip may have warned that the folder `is not on PATH` (from pip).

Cause: the folder holding `relay` is not on PATH, or this terminal was opened before PATH changed.
1. Open a **new** terminal (on Windows, a new window, not a new tab of an old one if it was started before the change).
2. Run the installer again with `--add-to-path`, or add the folder it printed yourself:
   - PowerShell: `[Environment]::SetEnvironmentVariable('Path', [Environment]::GetEnvironmentVariable('Path','User') + ';<folder>', 'User')`
   - bash: `echo 'export PATH="<folder>:$PATH"' >> ~/.bashrc` · zsh: the same with `~/.zshrc` · fish: `fish_add_path <folder>`
3. Check with `relay --version`.

### Another relay is in the way

Described. `relay --version` shows an older version, or another program answers. List every copy: `where.exe relay` (Windows) or `which -a relay`.
Remove the old one (`pipx uninstall project-relay`, `uv tool uninstall project-relay`, `python -m pip uninstall project-relay`), or move Relay's folder earlier in PATH.
`relay doctor` reports this as `relay on PATH is this version`. install.py refuses to replace a `~/.local/bin/relay` it did not create.

### File in use on Windows

Described. An update fails with `Access is denied` on `relay.exe`: Relay is running (a dashboard, or an agent's hook). Stop the dashboard (Ctrl+C), close Claude Code, and run the installer again.

### Disk full

Described. `No space left on device`: free some space. Installed with pipx on Windows, Relay and its dependencies took 24 MB (measured); a private environment adds pip, and pip's download cache needs room too, so keep about 100 MB free.

### PowerShell blocks scripts

Described. Activating a virtual environment with `Activate.ps1` fails because running scripts is disabled. install.py does not need activation.
If you manage your own environment, run its program directly (`.venv\Scripts\relay.exe`), or allow your own scripts with
`Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`.

### Long paths, OneDrive or special characters in the user folder

Described. Errors about a path being too long, files locked while syncing, or characters that break a tool. Install to a short local folder:
`py install.py --dir C:\relay\venv --add-to-path`. Avoid OneDrive-synced folders for the environment; the default (`%LOCALAPPDATA%`) is not synced.

### Claude Code reports a hook error at session start

The plugin runs `relay` at session start, on every prompt and at the end of each turn. If Claude Code cannot find it, it
shows one hook error at session start, in your shell's words; the other hooks end quietly (seen in a real session).
- Close Claude Code completely and start it again after installing, so it reads the new PATH.
- On macOS, apps started from the Dock or Finder may not read `~/.zshrc`. Start Claude Code from a terminal where `relay --version` works.
- In that terminal, `relay doctor` must show `ok   relay on PATH`.

### The Claude Code plugin does not install

Described. `/plugin marketplace add` needs the folder that contains `.claude-plugin/`, given as a full path. After that, `/plugin install relay@relay`.

### The hooks print nothing

Hooks only act in projects initialized and trusted on this machine. Run `relay init` in the project; `relay doctor` there shows `hooks trust this project`.

### Codex does not see the skill

Described; Codex support is not tested. `relay codex-skill --write` writes `~/.agents/skills/project-relay/SKILL.md`
(or `./.agents/...` with `--project`). Restart Codex and ask it to use `$project-relay`.

### Dashboard: the port is in use

Relay prints (reproduced, with the port you asked for and the system's reason in your language): `relay: cannot listen on port 8798 (...): try relay dashboard --port 0`. Another program uses the port; `--port 0` picks a free one.

### Dashboard: no browser opens

WSL, SSH or a server without a desktop. Run `relay dashboard --no-browser` and open the printed address in a browser on the same machine.
It listens on 127.0.0.1 only; from another computer use SSH forwarding: `ssh -L 8787:127.0.0.1:8787 <host>`, then open the address locally.
If a firewall asks about Relay, it does not need network access.

### An old version still runs after updating

`relay --version` shows the old number: run the installer again, or `pipx install --force ...` / `uv tool install --reinstall ...`,
then see [Another relay is in the way](#another-relay-is-in-the-way). Restart Claude Code afterwards.

### WSL

Described. Windows and WSL are separate systems: install Relay inside WSL with the Linux steps if your agent runs there.

### Something else failed

Open an issue with: your system and Python version, the last 20 lines of the installer's output, and the output of `relay doctor`.
Remove your user name and paths from them first.
