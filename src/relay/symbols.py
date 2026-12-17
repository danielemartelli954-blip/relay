"""Symbols and imports with Tree-sitter, for Python, JavaScript, TypeScript, Go, Rust and Java."""
from __future__ import annotations

import posixpath
from functools import lru_cache

import tree_sitter_go
import tree_sitter_java
import tree_sitter_javascript
import tree_sitter_python
import tree_sitter_rust
import tree_sitter_typescript
from tree_sitter import Language, Parser

GRAMMARS = {
    ".py": tree_sitter_python.language,
    ".js": tree_sitter_javascript.language,
    ".jsx": tree_sitter_javascript.language,
    ".mjs": tree_sitter_javascript.language,
    ".cjs": tree_sitter_javascript.language,
    ".ts": tree_sitter_typescript.language_typescript,
    ".tsx": tree_sitter_typescript.language_tsx,
    ".go": tree_sitter_go.language,
    ".rs": tree_sitter_rust.language,
    ".java": tree_sitter_java.language,
}
DEFINITIONS = {"function_definition", "class_definition", "function_declaration", "class_declaration",
               "method_definition", "interface_declaration", "type_alias_declaration", "enum_declaration",
               "type_spec", "method_declaration", "record_declaration",
               "function_item", "struct_item", "enum_item", "trait_item", "type_item"}
JS_ENDINGS = ("", ".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs", "/index.ts", "/index.js")


@lru_cache(maxsize=None)
def _parser(suffix: str) -> Parser:
    return Parser(Language(GRAMMARS[suffix]()))


def supported(name: str) -> bool:
    return posixpath.splitext(name)[1] in GRAMMARS


def parse(name: str, text: str) -> tuple[list[str], list[str]]:
    """(symbols defined, modules imported). The code is only parsed, never run."""
    if not supported(name):
        return [], []
    suffix = posixpath.splitext(name)[1]
    # Decided once per file, not once per node: on a large tree this was most of the time spent here.
    python, go, rust, java = suffix == ".py", suffix == ".go", suffix == ".rs", suffix == ".java"
    other = go or rust or java
    symbols, imports = set(), []
    stack = [_parser(posixpath.splitext(name)[1]).parse(text.encode()).root_node]
    value = lambda node: node.text.decode(errors="replace")
    while stack:
        node = stack.pop()
        stack.extend(node.children)
        kind = node.type
        if kind in DEFINITIONS:
            found = node.child_by_field_name("name")
            if found:
                symbols.add(value(found))
        elif go and kind == "import_spec":
            imports.append(value(node.child_by_field_name("path"))[1:-1])
        elif rust and kind == "use_declaration":
            imports.append(value(node.child_by_field_name("argument")))
        elif rust and kind == "mod_item" and not node.child_by_field_name("body"):
            imports.append("self::" + value(node.child_by_field_name("name")))
        elif java and kind == "import_declaration":
            imports.append(value(node)[len("import"):].strip(" ;").removeprefix("static "))
        elif kind == "variable_declarator":
            found, body = node.child_by_field_name("name"), node.child_by_field_name("value")
            if found and body and body.type in ("arrow_function", "function_expression"):
                symbols.add(value(found))
        elif python and kind == "import_statement":
            for child in node.named_children:
                target = child.child_by_field_name("name") if child.type == "aliased_import" else child
                imports.append(value(target))
        elif python and kind == "import_from_statement":
            module = value(node.child_by_field_name("module_name"))
            imports.append(module)
            joiner = "" if module.endswith(".") else "."
            for child in node.children_by_field_name("name"):
                target = child.child_by_field_name("name") if child.type == "aliased_import" else child
                imports.append(module + joiner + value(target))
        elif other:
            continue
        elif not python and kind in ("import_statement", "export_statement"):
            source = node.child_by_field_name("source")
            if source:
                imports.append(value(source)[1:-1])
        elif not python and kind == "call_expression":
            function, arguments = node.child_by_field_name("function"), node.child_by_field_name("arguments")
            if function and arguments and value(function) in ("require", "import"):
                imports += [value(a)[1:-1] for a in arguments.named_children if a.type == "string"]
    return sorted(symbols), imports


def comments(name: str, text: str) -> list[tuple[int, str]]:
    """(line number, text) of every comment line, so a marker inside a string is not a note."""
    found = []
    stack = [_parser(posixpath.splitext(name)[1]).parse(text.encode()).root_node]
    while stack:
        node = stack.pop()
        if "comment" in node.type:
            body = (node.text or b"").decode(errors="replace").split("\n")
            found += [(node.start_point[0] + 1 + i, line) for i, line in enumerate(body)]
        else:
            stack.extend(node.children)
    return sorted(found)


def tree(name: str, text: str):
    """The syntax tree's root. Parsing only."""
    return _parser(posixpath.splitext(name)[1]).parse(text.encode()).root_node


def resolve(importer: str, target: str, files: set[str]) -> str | None:
    """The project file an import points to, or None for outside libraries."""
    folder = posixpath.dirname(importer)
    if importer.endswith(".java"):
        path = target.replace(".", "/") + ".java"
        return next((f for f in sorted(files) if f == path or f.endswith("/" + path)), None)
    if importer.endswith(".go"):
        # A Go import names a folder; take the longest project folder it ends with.
        folders = {posixpath.dirname(f) for f in files if f.endswith(".go")} - {""}
        found = max((d for d in folders if target == d or target.endswith("/" + d)), key=len, default=None)
        return next((f for f in sorted(files) if found and posixpath.dirname(f) == found), None)
    if importer.endswith(".rs"):
        parts = target.split("{")[0].rstrip(":").split("::")
        if parts[0] == "crate":
            base, parts = "src", parts[1:]
        elif parts[0] == "self":
            base, parts = folder, parts[1:]
        else:
            return None
        while parts:
            stem = posixpath.join(base, *parts)
            for candidate in (f"{stem}.rs", posixpath.join(stem, "mod.rs")):
                if candidate in files:
                    return candidate
            parts = parts[:-1]
        return None
    if importer.endswith(".py"):
        dots = len(target) - len(target.lstrip("."))
        path = target[dots:].replace(".", "/")
        if dots:
            base = folder
            for _ in range(dots - 1):
                base = posixpath.dirname(base)
            bases = [base]
        else:
            bases = ["", "src", folder]
        for base in bases:
            stem = posixpath.join(base, path) if path else base
            for candidate in (f"{stem}.py", posixpath.join(stem, "__init__.py")):
                if candidate in files:
                    return candidate
        return None
    if not target.startswith("."):
        return None
    stem = posixpath.normpath(posixpath.join(folder, target))
    return next((stem + end for end in JS_ENDINGS if stem + end in files), None)


def graph(sources: dict[str, str]) -> dict[str, set[str]]:
    """file -> project files it imports."""
    files = set(sources)
    found = {}
    for name, text in sources.items():
        targets = (resolve(name, i, files) for i in parse(name, text)[1])
        found[name] = {t for t in targets if t and t != name}
    return found


def dependents(links: dict[str, set[str]], file: str) -> list[tuple[str, int]]:
    """Files that import `file`, directly (1) or through others (2, 3...)."""
    seen, level, result = {file}, {file}, []
    depth = 0
    while level:
        depth += 1
        level = {name for name, targets in links.items() if targets & level and name not in seen}
        seen |= level
        result += [(name, depth) for name in sorted(level)]
    return result
