"""CI check for install.py: run by the `install` job on Windows, macOS and Linux.

    python tools/ci_install_check.py venv|pipx|uv

Installs with the given method, proves the installed relay runs (version, doctor, init in a fresh folder),
checks --add-to-path did its job, then uninstalls. Run it only on a throwaway machine: it changes PATH.
"""
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import install  # noqa: E402

method = sys.argv[1]
windows = os.name == "nt"


def run(*command, check=True, cwd=None):
    print("$", " ".join(map(str, command)), flush=True)
    done = subprocess.run([str(c) for c in command], capture_output=True, text=True, cwd=cwd)
    print(done.stdout + done.stderr, flush=True)
    if check and done.returncode:
        raise SystemExit(f"failed with {done.returncode}")
    return done


extra = sys.argv[2:]  # e.g. --dir for a local trial; CI passes nothing
local = "--local" in extra  # local trial: no PATH change, no PATH check
extra = [a for a in extra if a != "--local"]
out = run(sys.executable, ROOT / "install.py", "--method", method, *([] if local else ["--add-to-path"]), *extra).stdout
line = next(x for x in out.splitlines() if x.startswith("Installed: "))
exe = Path(line.split(" at ", 1)[1].strip())
assert exe.is_file(), exe
version = run(exe, "--version").stdout.strip()
assert version == f"relay {__import__('tomllib').loads((ROOT / 'pyproject.toml').read_text())['project']['version']}", version

folder = str(exe.parent)
if local or install.on_path(folder):
    pass  # already on PATH on this machine: nothing to add
elif windows:
    import winreg
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as key:
        parts = [os.path.normcase(os.path.normpath(p)) for p in winreg.QueryValueEx(key, "Path")[0].split(";") if p]
        assert os.path.normcase(os.path.normpath(folder)) in parts, "user PATH not updated"
else:
    rc = [Path.home() / n for n in (".bashrc", ".zshrc")]
    assert any(p.exists() and f'export PATH="{folder}:' in p.read_text() for p in rc), "no PATH line written"

env = dict(os.environ, PATH=folder + os.pathsep + os.environ["PATH"])
with tempfile.TemporaryDirectory() as tmp:
    project = Path(tmp) / "shop"
    project.mkdir()
    (project / "cart.py").write_text("def total(items):\n    return sum(items)\n")
    doctor = subprocess.run([str(exe), "doctor"], capture_output=True, text=True, env=env)
    print(doctor.stdout, doctor.stderr, flush=True)
    for expected in ("ok   relay on PATH is this version", "ok   dependencies load", "ok   dashboard files present",
                     "ok   SQLite supports WAL"):
        assert expected in doctor.stdout, expected
    init = subprocess.run([str(exe), "init"], capture_output=True, text=True, env=env, cwd=project)
    assert init.returncode == 0, init.stdout + init.stderr
    assert (project / ".relay" / "state.db").is_file()

run(sys.executable, ROOT / "install.py", "--method", method, "--uninstall", *extra)
assert not exe.exists(), f"{exe} still there after uninstall"
print(f"install.py --method {method}: ok", flush=True)
