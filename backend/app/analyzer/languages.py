"""Source adapters. No repository code is imported or executed."""

import ast
import re
from dataclasses import dataclass
from pathlib import Path

from tree_sitter import Language, Parser
import tree_sitter_java
import tree_sitter_javascript
import tree_sitter_typescript

EXTENSIONS = {
    ".py": "python",
    ".js": "javascript",
    ".jsx": "javascript",
    ".mjs": "javascript",
    ".cjs": "javascript",
    ".ts": "typescript",
    ".tsx": "typescript",
    ".mts": "typescript",
    ".cts": "typescript",
    ".java": "java",
}
STYLES = {
    "python": "Google-style docstring",
    "javascript": "JSDoc",
    "typescript": "TSDoc",
    "java": "Javadoc",
}
GRAMMARS = {
    "java": Language(tree_sitter_java.language()),
    "javascript": Language(tree_sitter_javascript.language()),
    "typescript": Language(tree_sitter_typescript.language_typescript()),
    "tsx": Language(tree_sitter_typescript.language_tsx()),
}
IGNORED = {
    ".git",
    ".venv",
    "venv",
    "__pycache__",
    "node_modules",
    "dist",
    "build",
    "target",
    ".next",
    "coverage",
}


def language_of(path):
    return EXTENSIONS.get(Path(path).suffix.lower())


def source_files(root):
    for path in sorted(root.rglob("*")):
        rel = path.relative_to(root)
        if (
            language_of(path)
            and not IGNORED.intersection(rel.parts)
            and not path.name.endswith((".min.js", ".d.ts"))
            and path.is_file()
            and not path.is_symlink()
        ):
            yield path


def test_file(path):
    return (
        any(p.lower() in {"test", "tests", "__tests__"} for p in path.parts[:-1])
        or path.name.startswith("test_")
        or path.stem.endswith(("_test", ".test", ".spec", "Test", "Tests"))
    )


@dataclass
class Symbol:
    name: str
    lineno: int
    parameters: list
    existing: str | None
    code: str
    syntax: object
    start: int = 0
    end: int = 0
    supported: bool = True


def python_symbols(source):
    tree = ast.parse(source)
    lines = source.encode().split(b"\n")
    functions, classes = [], []
    segment_bytes = 0
    for node in ast.walk(tree):
        if isinstance(node, ast.ClassDef):
            classes.append(
                dict(
                    name=node.name,
                    line=node.lineno,
                    has_docstring=bool(ast.get_docstring(node)),
                )
            )
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        args = node.args
        names = [a.arg for a in args.posonlyargs + args.args + args.kwonlyargs]
        if args.vararg:
            names.append("*" + args.vararg.arg)
        if args.kwarg:
            names.append("**" + args.kwarg.arg)
        segment = lines[node.lineno - 1 : node.end_lineno]
        segment[-1] = segment[-1][: node.end_col_offset]
        segment[0] = segment[0][node.col_offset :]
        segment_bytes += sum(map(len, segment))
        if segment_bytes > 2_000_000 or len(functions) >= 5000:
            raise SyntaxError("File exceeds symbol or nested function limit.")
        functions.append(
            Symbol(
                node.name,
                node.lineno,
                names,
                ast.get_docstring(node),
                b"\n".join(segment).decode(),
                node,
            )
        )
    return functions, classes


def text(node):
    return node.text.decode() if node else ""


def parameter(node):
    if node.type in {"identifier", "shorthand_property_identifier_pattern"}:
        return text(node)
    if node.type == "rest_pattern":
        return parameter(node.named_children[-1])
    if node.type == "spread_parameter":
        return parameter(node.named_children[-1])
    if node.type in {"object_pattern", "array_pattern"}:
        return None
    for field in ("name", "pattern", "left"):
        child = node.child_by_field_name(field)
        if child:
            return parameter(child)
    return None


def comment_before(anchor, source):
    prev = anchor.prev_named_sibling
    if (
        prev
        and prev.type in {"comment", "block_comment"}
        and prev.text.startswith(b"/**")
        and not source[prev.end_byte : anchor.start_byte].strip()
    ):
        return prev
    return None


def parse_tree(path, source):
    grammar = "tsx" if path.suffix.lower() == ".tsx" else language_of(path)
    tree = Parser(GRAMMARS[grammar]).parse(source)
    if grammar == "java" and tree.root_node.has_error:
        # The pinned grammar predates Java module imports. Mask only the
        # contextual keyword inside a recognized import, preserving byte offsets.
        view = bytearray(source)
        for declaration in tree.root_node.named_children:
            if declaration.type != "import_declaration" or not declaration.has_error:
                continue
            match = re.fullmatch(rb"import\s+(module)\s+[\w.$]+\s*;", declaration.text)
            if match:
                start = declaration.start_byte + match.start(1)
                view[start : start + 6] = b"      "
        if view != source:
            tree = Parser(GRAMMARS[grammar]).parse(bytes(view))
    if tree.root_node.has_error:
        raise SyntaxError("Tree-sitter could not parse this file.")
    return tree.root_node


def tree_symbols(path, source):
    raw = source.encode()
    todo = [parse_tree(path, raw)]
    functions, classes = [], []
    segment_bytes = 0
    while todo:
        node = todo.pop()
        todo.extend(reversed(node.named_children))
        anchor = node
        name = node.child_by_field_name("name")
        if node.type in {"arrow_function", "function_expression", "generator_function"}:
            if node.parent.type != "variable_declarator":
                continue
            name = node.parent.child_by_field_name("name")
            anchor = node.parent.parent
            if sum(c.type == "variable_declarator" for c in anchor.named_children) != 1:
                continue
        elif node.type not in {
            "function_declaration",
            "generator_function_declaration",
            "method_definition",
            "method_declaration",
            "constructor_declaration",
            "class_declaration",
            "record_declaration",
        }:
            continue
        if not name or not node.child_by_field_name("body"):
            continue
        if anchor.parent and anchor.parent.type == "export_statement":
            anchor = anchor.parent
        doc = comment_before(anchor, raw)
        if node.type in {"class_declaration", "record_declaration"}:
            classes.append(
                dict(
                    name=text(name),
                    line=node.start_point.row + 1,
                    has_docstring=bool(doc),
                )
            )
            continue
        args = node.child_by_field_name("parameters")
        nodes = args.named_children if args else [node.child_by_field_name("parameter")]
        params = [
            parameter(n)
            for n in nodes
            if n
            and n.type not in {"comment", "block_comment", "this", "receiver_parameter"}
        ]
        segment_bytes += anchor.end_byte - anchor.start_byte
        if segment_bytes > 2_000_000 or len(functions) >= 5000:
            raise SyntaxError("File exceeds symbol or nested function limit.")
        functions.append(
            Symbol(
                text(name),
                node.start_point.row + 1,
                [p for p in params if p],
                text(doc) or None,
                text(anchor),
                node,
                doc.start_byte if doc else anchor.start_byte,
                doc.end_byte if doc else anchor.start_byte,
                None not in params,
            )
        )
    return functions, classes


def parse(path, source):
    return (
        python_symbols(source)
        if language_of(path) == "python"
        else tree_symbols(path, source)
    )


def tag_names(doc):
    names = re.findall(r"@param(?:eter)?[ \t]+(?:\{[^}\n]*\}[ \t]*)?(\[?[^\s\]]+)", doc)
    return [
        n.lstrip("[").split("=")[0]
        for n in names
        if not n.startswith("<") and "." not in n
    ]


def validate_comment(doc, parameters, language):
    warnings = []
    if (
        not re.fullmatch(r"/\*\*(?:(?!\*/).)+\*/", doc, re.S)
        or "\x00" in doc
        or (language == "java" and re.search(r"\\u+[0-9a-fA-F]{4}", doc))
    ):
        warnings.append("Expected one safe documentation block.")
    actual = tag_names(doc)
    if len(set(actual)) != len(actual):
        warnings.append("Duplicate parameter tag.")
    for kind, names in [
        ("Missing", set(parameters) - set(actual)),
        ("Unknown", set(actual) - set(parameters)),
    ]:
        if names:
            warnings.append(f"{kind} parameters: {', '.join(sorted(names))}")
    if not re.sub(r"[/\s*]", "", doc.split("@")[0]):
        warnings.append("Missing description.")
    return {"warnings": warnings, "is_valid": not warnings}


def inspect_symbol(symbol, language, validate_python):
    if not symbol.existing:
        return "missing", []
    if not symbol.supported:
        return None, ["Destructured parameter validation unavailable."]
    if language == "python":
        if not any(line.strip() == "Args:" for line in symbol.existing.splitlines()):
            return None, []
        result = validate_python(symbol.existing, symbol.parameters, symbol.code)
    else:
        result = validate_comment(symbol.existing, symbol.parameters, language)
    return ("stale" if not result["is_valid"] else None), result["warnings"]
