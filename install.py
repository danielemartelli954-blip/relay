"""Install Relay with one command, and explain any problem on the way.

    Windows:        py install.py
    macOS, Linux:   python3 install.py

Without a copy of the repository, download this one file first (see docs/INSTALLATION.md).
Options: --method auto|pipx|uv|venv, --add-to-path, --uninstall, --source, --dir, --dry-run.

It only uses Python's standard library and is written so that an old Python can still read it
and say what is needed. It never uses sudo and never changes PATH unless you pass --add-to-path.
"""
import os
import platform
import shutil
import subprocess
import sys

MINIMUM = (3, 11)
PACKAGE = "project-relay"
REPOSITORY = "https://github.com/danielemartelli954-blip/relay"
ARCHIVE = PACKAGE + " @ " + REPOSITORY + "/archive/refs/heads/main.zip"
GUIDE = REPOSITORY + "/blob/main/docs/INSTALLATION.md"
WINDOWS = os.name == "nt"
MARK = "# added by Relay's install.py"

# Text pip prints for common failures -> what to do. Each entry has a section in docs/INSTALLATION.md.
KNOWN = [
    ("Cannot save pipx metadata", "pipx refused its own folder because another account can change it. Run install.py "
     "with --method venv, or set PIPX_HOME and PIPX_BIN_DIR to folders only you can change.", "pipx-refuses-its-folder"),
    ("externally-managed-environment", "This Python is managed by your system and refuses pip installs. "
     "install.py avoids that by using pipx, uv or its own environment; run it again with --method venv.", "externally-managed-environment"),
    ("requires a different Python", "Relay needs Python 3.11 or newer for this install. Run install.py with a newer Python.", "python-is-too-old"),
    ("ensurepip is not available", "Your Python cannot create environments. On Debian or Ubuntu: "
     "sudo apt install python3-venv (or python3.X-venv for your version), then run install.py again.", "no-venv-module"),
    ("CERTIFICATE_VERIFY_FAILED", "The download was blocked by a certificate check, usually a company proxy or antivirus "
     "inspecting HTTPS. See the network section of the guide.", "network-problems"),
    ("ProxyError", "A proxy refused the connection. Set HTTPS_PROXY (see the network section of the guide).", "network-problems"),
    ("Failed to establish a new connection", "No connection to the package index (pypi.org) or GitHub.", "network-problems"),
    ("Could not find a version that satisfies", "pip could not find a package for this Python or system. "
     "Check your Python version and connection; see the guide.", "no-matching-package"),
    ("Microsoft Visual C++", "A dependency tried to compile from source. Use Python 3.11 to 3.14 from python.org, "
     "where ready-made packages exist.", "a-compiler-is-needed"),
    ("error: command 'gcc' failed", "A dependency tried to compile from source. Use a standard Python 3.11 to 3.14; on Alpine "
     "install build-base first.", "a-compiler-is-needed"),
    ("Permission denied", "No permission to write there. Do not use sudo: install.py installs for your user only.", "permission-denied"),
    ("Access is denied", "Windows refused to replace a file, usually because relay is running (a dashboard or an agent's hook). "
     "Close it and run install.py again.", "file-in-use-on-windows"),
    ("No space left on device", "The disk is full.", "disk-full"),
    ("Cannot find command 'git'", "git is not needed: install.py downloads an archive. Remove git+ from --source.", "git-is-not-found"),
]


def say(text=""):
    print(text)
    sys.stdout.flush()


def fail(text, section=None):
    say("")
    say("Relay was not installed. " + text)
    if section:
        say("More help: " + GUIDE + "#" + section)
    sys.exit(1)


def check_python():
    if sys.version_info[:2] >= MINIMUM:
        return
    found = "{0}.{1}.{2}".format(*sys.version_info[:3])
    if WINDOWS:
        how = ("Install Python 3.13 from https://www.python.org/downloads/ (tick 'Add python.exe to PATH'), "
               "or run: winget install Python.Python.3.13 . Then run: py -3.13 install.py")
    elif sys.platform == "darwin":
        how = "Run: brew install python@3.13 (or use the installer from python.org), then: python3.13 install.py"
    else:
        how = ("Install Python 3.11 or newer with your package manager (for example: sudo apt install python3.12 "
               "python3.12-venv), then run install.py with it (python3.12 install.py).")
    fail("It needs Python 3.11 or newer; this is Python {0}. {1}".format(found, how), "python-is-too-old")


def default_dir():
    if WINDOWS:
        base = os.environ.get("LOCALAPPDATA") or os.path.expanduser("~\\AppData\\Local")
        return os.path.join(base, "relay", "venv")
    base = os.environ.get("XDG_DATA_HOME") or os.path.expanduser("~/.local/share")
    return os.path.join(base, "relay", "venv")


def default_source():
    here = os.path.dirname(os.path.abspath(__file__))
    if os.path.isfile(os.path.join(here, "pyproject.toml")) and os.path.isdir(os.path.join(here, "src", "relay")):
        return here  # run from a copy of the repository
    return ARCHIVE


def run(command, dry):
    say("  $ " + " ".join('"{0}"'.format(c) if " " in c else c for c in command))
    if dry:
        return 0, ""
    process = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    lines = []
    for raw in iter(process.stdout.readline, b""):
        line = raw.decode("utf-8", "replace").rstrip()
        lines.append(line)
        if line.strip() and not line.startswith("[notice]"):
            say("    " + line)
    process.wait()
    return process.returncode, "\n".join(lines)


def explain(output):
    for needle, text, section in KNOWN:
        if needle in output:
            fail(text, section)
    fail("The command above failed; its last lines say why.", "something-else-failed")


def on_path(folder):
    norm = os.path.normcase(os.path.normpath(folder))
    return any(os.path.normcase(os.path.normpath(p)) == norm for p in os.environ.get("PATH", "").split(os.pathsep) if p)


def install_with_pipx(source, dry):
    code, out = run([shutil.which("pipx"), "install", "--force", source], dry)
    if code:
        explain(out)
    code, out = (0, "") if dry else _capture([shutil.which("pipx"), "environment", "--value", "PIPX_BIN_DIR"])
    return os.path.normpath(out.strip() or os.path.expanduser(os.path.join("~", ".local", "bin")))


def install_with_uv(source, dry):
    uv = shutil.which("uv")
    code, out = run([uv, "tool", "install", "--force", "--reinstall", source], dry)
    if code:
        explain(out)
    code, out = (0, "") if dry else _capture([uv, "tool", "dir", "--bin"])
    return os.path.normpath(out.strip() or os.path.expanduser(os.path.join("~", ".local", "bin")))


def _capture(command):
    try:
        done = subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        return done.returncode, done.stdout.decode("utf-8", "replace")
    except OSError:
        return 1, ""


def install_with_venv(source, folder, dry):
    try:
        import ensurepip  # noqa: F401
        import venv  # noqa: F401
    except ImportError:
        fail("This Python has no venv or ensurepip module. On Debian or Ubuntu: sudo apt install python3-venv "
             "(or python3.X-venv). Or install pipx and run install.py again.", "no-venv-module")
    marker = os.path.join(folder, "relay-install.txt")
    if os.path.exists(folder) and os.listdir(folder) and not os.path.exists(marker):
        fail("{0} exists and was not made by install.py. Choose another folder with --dir.".format(folder), "something-else-failed")
    if not os.path.exists(os.path.join(folder, "pyvenv.cfg")):
        code, out = run([sys.executable, "-m", "venv", folder], dry)
        if code:
            explain(out)
    if not dry:
        with open(marker, "w") as handle:
            handle.write("Environment made by Relay's install.py. Delete this folder to remove Relay.\n")
    scripts = os.path.join(folder, "Scripts" if WINDOWS else "bin")
    python = os.path.join(scripts, "python.exe" if WINDOWS else "python")
    code, out = run([python, "-m", "pip", "install", "--upgrade", "--disable-pip-version-check", "pip"], dry)
    if code:
        explain(out)
    code, out = run([python, "-m", "pip", "install", "--upgrade", "--disable-pip-version-check", source], dry)
    if code:
        explain(out)
    # pip keeps an installed package when the version number has not changed, so an update would install nothing.
    code, out = run([python, "-m", "pip", "install", "--force-reinstall", "--no-deps", "--disable-pip-version-check", source], dry)
    if code:
        explain(out)
    if WINDOWS:
        return scripts
    link_dir = os.path.expanduser("~/.local/bin")
    link = os.path.join(link_dir, "relay")
    if not dry:
        if not os.path.isdir(link_dir):
            os.makedirs(link_dir)
        if os.path.islink(link) or os.path.exists(link):
            if not (os.path.islink(link) and os.path.realpath(link).startswith(os.path.realpath(folder))):
                fail("{0} already exists and is not Relay's. Move it away or use --method pipx.".format(link), "another-relay-is-in-the-way")
            os.remove(link)
        os.symlink(os.path.join(scripts, "relay"), link)
    return link_dir


def path_help(folder):
    if WINDOWS:
        return ("  PowerShell (for your user, permanent):\n"
                "    [Environment]::SetEnvironmentVariable('Path', [Environment]::GetEnvironmentVariable('Path','User') "
                "+ ';{0}', 'User')\n  or run install.py again with --add-to-path.".format(folder))
    shell = os.path.basename(os.environ.get("SHELL", ""))
    if shell == "fish":
        return "  fish:  fish_add_path {0}".format(folder)
    rc = "~/.zshrc" if shell == "zsh" else "~/.bashrc"
    return ("  {0}:  echo 'export PATH=\"{1}:$PATH\"' >> {2}\n  or run install.py again with --add-to-path."
            .format(shell or "your shell", folder, rc))


def add_to_path(folder, dry):
    if on_path(folder):
        return
    if dry:
        say("  (would add {0} to PATH)".format(folder))
        return
    if WINDOWS:
        import ctypes
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment", 0, winreg.KEY_READ | winreg.KEY_WRITE) as key:
            try:
                current, kind = winreg.QueryValueEx(key, "Path")
            except OSError:
                current, kind = "", winreg.REG_EXPAND_SZ
            parts = [p for p in current.split(";") if p]
            if folder not in parts:
                winreg.SetValueEx(key, "Path", 0, kind, ";".join(parts + [folder]))
        ctypes.windll.user32.SendMessageTimeoutW(0xFFFF, 0x1A, 0, "Environment", 2, 5000, None)
        say("  Added {0} to your user PATH.".format(folder))
        return
    shell = os.path.basename(os.environ.get("SHELL", ""))
    if shell == "fish":
        subprocess.call(["fish", "-c", "fish_add_path " + folder])
        return
    rc = os.path.expanduser("~/.zshrc" if shell == "zsh" else "~/.bashrc")
    existing = open(rc).read() if os.path.exists(rc) else ""
    if 'export PATH="{0}:'.format(folder) not in existing:
        with open(rc, "a") as handle:
            handle.write('\n{0}\nexport PATH="{1}:$PATH"\n'.format(MARK, folder))
    say("  Added {0} to PATH in {1}.".format(folder, rc))


def uninstall(method, folder, dry):
    say("Removing Relay (project memory in each project's .relay folder is kept; "
        "run relay uninstall --yes in a project first to remove that too).")
    if method in ("auto", "pipx") and shutil.which("pipx"):
        run([shutil.which("pipx"), "uninstall", PACKAGE], dry)
    if method in ("auto", "uv") and shutil.which("uv"):
        run([shutil.which("uv"), "tool", "uninstall", PACKAGE], dry)
    if method in ("auto", "venv") and os.path.exists(os.path.join(folder, "relay-install.txt")):
        say("  removing " + folder)
        if not dry:
            shutil.rmtree(folder)
        link = os.path.expanduser("~/.local/bin/relay")
        if not WINDOWS and os.path.islink(link) and not dry:
            os.remove(link)
    say("Done. If you added Relay's folder to PATH, you can remove that line too.")


def main(argv):
    import argparse
    parser = argparse.ArgumentParser(description="Install Relay for your user.")
    parser.add_argument("--method", choices=["auto", "pipx", "uv", "venv"], default="auto",
                        help="auto uses pipx, then uv, then a private environment")
    parser.add_argument("--source", default=None, help="what to install (default: this folder, or the GitHub archive)")
    parser.add_argument("--dir", default=None, help="folder for the private environment (venv method)")
    parser.add_argument("--add-to-path", action="store_true", help="add Relay's folder to your user PATH")
    parser.add_argument("--uninstall", action="store_true")
    parser.add_argument("--dry-run", action="store_true", help="show the commands without running them")
    opts = parser.parse_args(argv)

    say("Relay installer, Python {0} on {1} {2}".format(platform.python_version(), platform.system(), platform.machine()))
    check_python()
    folder = os.path.abspath(opts.dir or default_dir())
    if opts.uninstall:
        uninstall(opts.method, folder, opts.dry_run)
        return 0
    source = opts.source or default_source()
    if opts.method == "auto":
        methods = [m for m in ("pipx", "uv") if shutil.which(m)] + ["venv"]
    else:
        methods = [opts.method]
        if opts.method in ("pipx", "uv") and not shutil.which(opts.method):
            fail("{0} is not installed or not on PATH. Use --method venv, or install {0} first.".format(opts.method),
                 "something-else-failed")
    install = {"pipx": lambda: install_with_pipx(source, opts.dry_run), "uv": lambda: install_with_uv(source, opts.dry_run),
               "venv": lambda: install_with_venv(source, folder, opts.dry_run)}
    for position, method in enumerate(methods):
        say("Installing from {0} with {1}.".format(source, method))
        try:
            bin_dir = install[method]()
            break
        except SystemExit:
            if position == len(methods) - 1:
                raise
            say("\n{0} did not work; trying {1} instead.\n".format(method, methods[position + 1]))
    if opts.dry_run:
        say("\nDry run: nothing was installed.")
        return 0

    exe = os.path.join(bin_dir, "relay.exe" if WINDOWS else "relay")
    code, out = _capture([exe, "--version"])
    if code:
        fail("Relay was installed but does not start ({0}). Run it once by hand to see why.".format(exe), "something-else-failed")
    say("\nInstalled: {0} at {1}".format(out.strip(), exe))

    if opts.add_to_path:
        add_to_path(bin_dir, False)
    if on_path(bin_dir):
        other = shutil.which("relay")
        if other and os.path.normcase(os.path.dirname(os.path.realpath(other))) != os.path.normcase(os.path.realpath(bin_dir)) \
                and os.path.normcase(os.path.dirname(other)) != os.path.normcase(bin_dir):
            say("\nNote: another relay comes first on PATH: {0}. Remove it, or it will run instead.".format(other))
        say("\nrelay is on PATH. Next, in a project folder:  relay init   then   relay dashboard")
    elif opts.add_to_path:
        say("\nOpen a new terminal (and restart Claude Code or your editor) so it sees the new PATH. "
            "Then, in a project folder:  relay init")
    else:
        say("\nOne step left: {0} is not on your PATH yet, so typing relay will not work.".format(bin_dir))
        say(path_help(bin_dir))
        say("Then open a new terminal, and restart Claude Code or your editor so their hooks find relay.")
    say("Check everything at any time with:  relay doctor")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
