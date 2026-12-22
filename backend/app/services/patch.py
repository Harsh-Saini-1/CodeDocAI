"""Create a single reviewable diff without writing to the repository."""

import ast
import difflib
import re


def make_patch(path, source, node, text):
    name = path.as_posix()
    if not re.fullmatch(r"[\w./ -]+", name) or not text.strip():
        return None
    from app.analyzer.languages import Symbol, parse_tree, language_of, validate_comment

    if isinstance(node, Symbol):
        if not validate_comment(text, node.parameters, language_of(path))["is_valid"]:
            return None
        raw = source.encode()
        indent = raw[: node.start].split(b"\n")[-1]
        if indent.strip():
            indent = b""
        block = text.encode().replace(b"\n", b"\n" + indent)
        sep = b"" if node.end > node.start else b"\n" + indent
        patched = raw[: node.start] + block + sep + raw[node.end :]
        try:
            parse_tree(path, patched)
        except SyntaxError:
            return None
        return unified(name, source, patched.decode())
    first = node.body[0]
    old = ast.get_docstring(node, clean=False)
    lines = source.split("\n")

    # AST columns count bytes. Escape arbitrary model output as a literal.
    def offset(n, col):
        return sum(len(line) + 1 for line in lines[: n - 1]) + len(
            lines[n - 1].encode()[:col].decode()
        )

    start = offset(first.lineno, first.col_offset)
    end = offset(first.end_lineno, first.end_col_offset) if old is not None else start
    prefix = lines[first.lineno - 1].encode()[: first.col_offset].decode()
    sep = "" if old is not None else ("; " if prefix.strip() else "\n" + prefix)
    literal = ascii(text)
    if not prefix.strip() and all(c.isprintable() or c == "\n" for c in text):
        escaped = text.replace("\\", "\\\\").replace('"', '\\"')
        literal = '"""' + escaped.replace("\n", "\n" + prefix) + '"""'
    changed = source[:start] + literal + sep + source[end:]
    try:
        tree = ast.parse(changed)
        fn = next(
            n
            for n in ast.walk(tree)
            if type(n) is type(node)
            and (n.lineno, n.col_offset) == (node.lineno, node.col_offset)
        )
        if ast.get_docstring(fn, clean=False) != text and ast.get_docstring(fn) != text:
            return None
    except (SyntaxError, StopIteration, RecursionError):
        return None
    return unified(name, source, changed)


def unified(name, source, changed):
    diff = difflib.unified_diff(
        source.splitlines(True), changed.splitlines(True), "a/" + name, "b/" + name
    )
    return "".join(
        line if line.endswith("\n") else line + "\n\\ No newline at end of file\n"
        for line in diff
    )
