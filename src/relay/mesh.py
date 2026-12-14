"""Cross-project impact: which other projects use what you just changed."""
from __future__ import annotations

import difflib
import hashlib
import json
import re
import sys
from pathlib import Path

from . import symbols
from .engine import SKIP_DIRS, Relay, _read, atomic_write

PYTHON = ".py"
JS_REQUIRE = re.compile(r"(?:const|let|var)\s*\{([^}]*)\}\s*=\s*require\(\s*['\"]([^'\"]+)['\"]")
JS_WHOLE = re.compile(r"(?:import\s+\*\s+as\s+(\w+)\s+from\s*|(?:const|let|var)\s+(\w+)\s*=\s*require\(\s*)['\"]([^'\"]+)['\"]")
PY_AS = re.compile(r"^\s*(?:from\s+([\w.]+)\s+)?import\s+([\w.]+)\s+as\s+(\w+)", re.M)
RISK = {"removed": "high", "renamed": "high", "signature changed": "medium", "body changed": "low"}
JS_NAMED = re.compile(r"import\s*(?:type\s*)?\{([^}]*)\}\s*from\s*['\"]([^'\"]+)['\"]")


def _signatures(text: str, name: str) -> dict[str, list[str]]:
    """symbol -> [first line of the definition, hash of its indented block]."""
    lines = text.split("\n")
    wanted = set(symbols.parse(name, text)[0])
    found = {}
    pattern = re.compile(r"^(\s*).*?\b(?:def|class|function|const|let|interface|type|enum|func|fn|struct|trait|record)\s+(\w+)")
    digest = lambda value: hashlib.sha256(value.encode()).hexdigest()[:16]
    for i, line in enumerate(lines):
        match = pattern.match(line)
        if not match or match.group(2) not in wanted or match.group(2) in found:
            continue
        symbol, indent, end = match.group(2), len(match.group(1)), i + 1
        while end < len(lines) and (not lines[end].strip() or lines[end][:1] in ("}", ")")
                                    or len(lines[end]) - len(lines[end].lstrip()) > indent):
            end += 1
        body = "\n".join(lines[i:end]).rstrip()
        found[symbol] = [line.strip(), digest(body), digest(re.sub(rf"\b{re.escape(symbol)}\b", "_", body))]
    return found


def _wanted(file: str, text: str) -> set[tuple[str, str]]:
    """(module, symbol) pairs a file asks for, by name or through the whole module."""
    if file.endswith(PYTHON):
        imports = symbols.parse(file, text)[1]
        pairs = {(i.rpartition(".")[0], i.rpartition(".")[2]) for i in imports if "." in i}
        aliases = [(i, i) for i in imports] + [(i.rpartition(".")[2], i) for i in imports if "." in i]
        aliases += [(alias, f"{base}.{name}" if base else name) for base, name, alias in PY_AS.findall(text)]
        for alias, module in aliases:
            pairs |= {(module, attr) for attr in re.findall(rf"(?<![\w.]){re.escape(alias)}\.(\w+)", text)}
        return pairs
    pairs = {(source, re.split(r"\s+as\s+|:", part.strip())[0].strip())
             for pattern in (JS_NAMED, JS_REQUIRE) for names, source in pattern.findall(text)
             for part in names.split(",") if part.strip()}
    for star, plain, source in JS_WHOLE.findall(text):
        pairs |= {(source, attr) for attr in re.findall(rf"(?<![\w.]){star or plain}\.(\w+)", text)}
    return pairs


def _rename(file: str, text: str, old: str, new: str) -> str:
    """Rename a symbol in code only: strings, comments and other objects' attributes stay."""
    modules = {m.rpartition(".")[2] for m in symbols.parse(file, text)[1]} | {a for _, _, a in PY_AS.findall(text)}
    modules |= {star or plain for star, plain, _ in JS_WHOLE.findall(text)}
    listed = [names for pattern in (JS_NAMED, JS_REQUIRE) for names, _ in pattern.findall(text)]
    listed += re.findall(r"^\s*from\s+[\w.]+\s+import\s+(\([^)]*\)|[^\n#]*)", text, re.M)
    by_name = any(re.search(rf"\b{re.escape(old)}\b", names) for names in listed)
    spots = []
    stack = [symbols.tree(file, text)]
    while stack:
        node = stack.pop()
        stack.extend(node.children)
        if not node.type.endswith("identifier") and "identifier_pattern" not in node.type:
            continue
        if node.text.decode(errors="replace") != old:
            continue
        parent = node.parent
        is_field = lambda name, parent=parent, node=node: parent.child_by_field_name(name) == node
        if parent.type == "keyword_argument" and is_field("name"):
            continue
        if (parent.type == "attribute" and is_field("attribute")) or (
                parent.type == "member_expression" and is_field("property")):
            owner = parent.child_by_field_name("object")
            if owner is None or owner.text.decode(errors="replace") not in modules:
                continue
        elif not by_name:
            continue
        spots.append((node.start_byte, node.end_byte))
    data = text.encode("utf-8")
    for start, end in sorted(spots, reverse=True):
        data = data[:start] + new.encode() + data[end:]
    return data.decode("utf-8")


def discover(root: Path) -> dict[str, dict[str, str]]:
    """Every direct subfolder with Python, JavaScript or TypeScript files is a project."""
    projects = {}
    for folder in sorted(p for p in root.iterdir() if p.is_dir() and p.name not in SKIP_DIRS
                         and not p.name.startswith(".")):
        relay = Relay(folder)
        sources = {n: _read(folder / n) or "" for n in relay.snapshot() if symbols.supported(n)}
        if sources:
            projects[folder.name] = sources
    return projects


def _package_names(root: Path, project: str) -> set[str]:
    names = {project, project.replace("-", "_")}
    manifest = root / project / "package.json"
    if manifest.is_file():
        try:
            names.add(json.loads(manifest.read_text(encoding="utf-8")).get("name") or project)
        except (ValueError, OSError, AttributeError):
            pass
    return names


def uses(root: Path, projects: dict) -> list[dict]:
    """Imports that cross from one project into another: who, where, what."""
    exported = {p: {f: set(symbols.parse(f, t)[0]) for f, t in files.items()} for p, files in projects.items()}
    packages = {p: _package_names(root, p) for p in projects}
    found = []
    for user, files in projects.items():
        for file, text in files.items():
            for module, symbol in sorted(_wanted(file, text)):
                if file.endswith(PYTHON) and symbols.resolve(file, module, set(files)):
                    continue
                for target in (p for p in projects if p != user):
                    if file.endswith(PYTHON):
                        top, _, rest = module.partition(".")
                        if top in sys.stdlib_module_names and top not in packages[target]:
                            continue
                        # The package may be the project folder itself, or a folder inside it.
                        paths = [module.replace(".", "/")]
                        if top in packages[target] and rest:
                            paths.append(rest.replace(".", "/"))
                        where = [f for path in paths
                                 for f in (f"{path}.py", f"src/{path}.py", f"{path}/__init__.py", f"src/{path}/__init__.py")
                                 if f in exported[target]]
                    elif module.startswith("."):
                        path = (root / user / file).parent.joinpath(module).resolve()
                        if not path.is_relative_to(root / target):
                            continue
                        stem = path.relative_to(root / target).as_posix()
                        where = [stem + e for e in symbols.JS_ENDINGS if stem + e in exported[target]]
                    else:
                        package = next((n for n in packages[target] if module == n or module.startswith(n + "/")), None)
                        where = list(exported[target]) if package else []
                    hit = next((f for f in where if symbol in exported[target][f]), None)
                    if hit:
                        line = next((n for n, row in enumerate(text.split("\n"), 1)
                                     if re.search(rf"\b{re.escape(symbol)}\b", row)), 1)
                        found.append({"user": user, "file": file, "line": line, "target": target,
                                      "target_file": hit, "symbol": symbol})
    return found


class Mesh:
    def __init__(self, root: str | Path):
        self.root = Path(root).resolve()
        self.file = self.root / ".relay-mesh" / "mesh.json"

    def _scan(self) -> dict:
        projects = discover(self.root)
        signatures = {p: {f"{f}:{s}": v for f, t in files.items() for s, v in _signatures(t, f).items()}
                      for p, files in projects.items()}
        return {"projects": sorted(projects), "signatures": signatures, "uses": uses(self.root, projects)}

    def load(self) -> dict:
        if not self.file.exists():
            raise ValueError("no mesh yet: run relay mesh init")
        return json.loads(self.file.read_text(encoding="utf-8"))

    def sync(self) -> dict:
        """Take the projects as they are now as the baseline."""
        state = self._scan()
        self.file.parent.mkdir(exist_ok=True)
        (self.file.parent / ".gitignore").write_text("*\n", encoding="utf-8")
        atomic_write(self.file, json.dumps(state))
        return state

    def impact(self, project: str) -> list[dict]:
        """Changes in `project` since the last sync, with the places elsewhere that use them."""
        before = self.load()
        if project not in before["signatures"]:
            raise ValueError(f"unknown project: {project} (known: {', '.join(before['projects'])})")
        scan = self._scan()
        now = scan["signatures"].get(project, {})
        old = before["signatures"][project]
        sources = discover(self.root)
        links = {p: symbols.graph(files) for p, files in sources.items()}
        changes = []
        for key, (signature, body, *shape) in old.items():
            file, symbol = key.rsplit(":", 1)
            renamed = None
            if key not in now:
                kind = "removed"
                renamed = next((k.rsplit(":", 1)[1] for k, v in now.items()
                                if k not in old and k.rsplit(":", 1)[0] == file and shape and v[2] == shape[0]), None)
                if renamed:
                    kind = "renamed"
            elif now[key][0] != signature:
                kind = "signature changed"
            elif now[key][1] != body:
                kind = "body changed"
            else:
                continue
            users = [u for u in before["uses"] if u["target"] == project and u["target_file"] == file and u["symbol"] == symbol]
            tests = set()
            for u in users:
                if u["user"] in links:
                    near = [u["file"]] + [n for n, _ in symbols.dependents(links[u["user"]], u["file"])]
                    tests |= {f"{u['user']}/{n}" for n in near if "test" in n.lower()}
            after = f"{file}:{renamed}" if renamed else key
            changes.append({"symbol": symbol, "file": file, "change": kind, "before": signature,
                            "after": now.get(after, [""])[0], "renamed_to": renamed, "users": users,
                            "risk": RISK[kind] if users else "none", "tests": sorted(tests)})
        return sorted(changes, key=lambda c: (not c["users"], c["symbol"]))

    def migrate(self, project: str, write: bool = False) -> tuple[str, list[str]]:
        """Apply pure renames to the projects that use them. Everything else is left to a person."""
        edits: dict[Path, tuple[str, str]] = {}
        manual = []
        for c in self.impact(project):
            for u in c["users"]:
                path = self.root / u["user"] / u["file"]
                where = f"{u['user']}/{u['file']}:{u['line']}"
                if c["change"] != "renamed":
                    manual.append(f"{where}: {c['symbol']} {c['change']}")
                    continue
                before, text = edits.get(path) or (path.read_bytes().decode("utf-8"),) * 2
                if re.search(rf"\b{re.escape(c['renamed_to'])}\b", text):
                    manual.append(f"{where}: {c['renamed_to']} already appears in the file")
                    continue
                after = _rename(u["file"], text, c["symbol"], c["renamed_to"])
                if after == text:
                    manual.append(f"{where}: {c['symbol']} renamed to {c['renamed_to']}")
                    continue
                edits[path] = (before, after)
        diff = "".join("".join(difflib.unified_diff(
            before.splitlines(True), after.splitlines(True), *[path.relative_to(self.root).as_posix()] * 2))
            for path, (before, after) in edits.items())
        if write:
            for path, (_, after) in edits.items():
                path.write_bytes(after.encode("utf-8"))
        return diff, manual


def guide(project: str, changes: list[dict]) -> str:
    """What to look at. It never edits anyone's code."""
    out = [f"# Migration guide: {project}", ""]
    for c in changes:
        out += [f"## {c['symbol']} ({c['change']}, risk: {c['risk']})", f"- was: `{c['before']}`"]
        if c["after"]:
            out.append(f"- now: `{c['after']}`")
        out += [f"- check {u['user']}/{u['file']}:{u['line']}" for u in c["users"]] or ["- no other project imports it"]
        out += [f"- run {t}" for t in c["tests"]]
        out.append("")
    out.append("Risk levels: removed or renamed = high, signature = medium, body = low. They are rules, not measurements.")
    return "\n".join(out)
