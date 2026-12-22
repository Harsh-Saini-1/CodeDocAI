import io
import json
import zipfile

import pytest
from app.analyzer.github_repository import extract_source_snapshot
from app.analyzer.languages import parse, validate_comment
from app.analyzer.parser import analyze_repository
from app.services import comment_agent, orchestrator

SOURCES = {
    "py": "def twice(x):\n    return x*2\n",
    "js": "export function twice(x) { return x*2; }",
    "ts": "export const twice = (x: number): number => x*2;",
    "java": "class Demo {\n    public int twice(int x) { return x*2; }\n}",
}


def test_archive(tmp_path):
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, "w") as archive:
        for suffix, src in SOURCES.items():
            archive.writestr("root/demo." + suffix, src)
        archive.writestr("root/node_modules/a.js", "alert()")
        archive.writestr("root/ignored.txt", "other")
    assert extract_source_snapshot(stream.getvalue(), tmp_path) == 4
    result = analyze_repository(tmp_path)
    assert result["summary"]["languages"] == dict(
        python=1, javascript=1, typescript=1, java=1
    )
    assert result["summary"]["undocumented_functions"] == 4
    assert all(f["parameters"] == ["x"] for f in result["functions"])


@pytest.mark.parametrize("suffix", SOURCES)
def test_doc_mismatch(tmp_path, suffix):
    path = tmp_path / ("demo." + suffix)
    for name, expected in [("old", "stale"), ("x", None)]:
        code = SOURCES[suffix]
        if suffix == "py":
            code = code.replace(
                "    return",
                f'    """Double.\n\n    Args:\n        {name}: Input.\n    """\n    return',
            )
        else:
            at = code.index("public") if suffix == "java" else 0
            code = (
                code[:at]
                + "/** Double.\n * @param "
                + name
                + " - Input.\n */\n"
                + code[at:]
            )
        path.write_text(code)
        fn = analyze_repository(tmp_path)["functions"][0]
        assert fn["issue"] == expected
        assert fn["has_docstring"]


@pytest.mark.parametrize("suffix", ["js", "ts", "java"])
def test_revision_patch_and_cache(tmp_path, suffix, monkeypatch):
    path = tmp_path / ("example." + suffix)
    path.write_text(SOURCES[suffix])
    answers = iter(["old", "x"])

    def mock(*a, **kw):
        return json.dumps(
            {
                "documentation": "/** Double.\n * @param "
                + next(answers)
                + " - Number.\n */"
            }
        )

    monkeypatch.setattr(comment_agent, "generate_text", mock)
    monkeypatch.setattr(
        orchestrator,
        "verify_documentation",
        lambda **kw: dict(approved=True, quality_score=93),
    )
    for cached in [False, True]:
        result = orchestrator.orchestrate_repository_docs(tmp_path)
        s = result["suggestions"][0]
        assert s["cached"] == cached
        assert s["revision_attempts"] == 1 and s["final_status"] == "approved"
        assert "@param x" in s["patch"]


def test_reject_extra_content():
    for doc in [
        "/** summary */ code(); /** x */",
        r"/** x \u002a\u002f */",
        "/** x */\nclass X {}",
    ]:
        assert not validate_comment(doc, [], "java")["is_valid"]


@pytest.mark.parametrize(
    "ext,code,names",
    [
        ("tsx", "const render = (x: string) => <b>{x}</b>;", ["x"]),
        ("js", "class A { log(a=1,...args) {return a;} }", ["a", "args"]),
        ("java", "class A { A(String... xs) {} }", ["xs"]),
        ("ts", "function f(a:string, b?:number){return b}", ["a", "b"]),
    ],
)
def test_edge_cases(tmp_path, ext, code, names):
    fns, _ = parse(tmp_path / ("file." + ext), code)
    assert fns[0].parameters == names


def test_inline_tags_normalized():
    doc = comment_agent.normalize_tags("/** Sum. @param x Input. @return Value. */")
    assert doc == "/**\n * Sum.\n * @param x Input.\n * @return Value.\n */"
    assert comment_agent.normalize_tags(doc) == doc
    invalid = "/** x */ code(); /** y */"
    assert comment_agent.normalize_tags(invalid) == invalid


def test_java_module_import(tmp_path):
    src = "import module example.api;\nvoid main() { run(); }\n"
    functions, _ = parse(tmp_path / "Demo.java", src)
    assert functions[0].name == "main"
    assert functions[0].lineno == 2 and functions[0].code == "void main() { run(); }"
