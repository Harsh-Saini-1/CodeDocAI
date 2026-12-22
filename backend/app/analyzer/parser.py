
import ast
from pathlib import Path


IGNORED_DIRS = {
    ".git",
    ".venv",
    "venv",
    "__pycache__",
    "node_modules",
    "dist",
    "build"
}

TEST_DIR_NAMES = {"test", "tests"}


class CodeAnalyzer(ast.NodeVisitor):

    def __init__(self, file_path):
        self.file_path = file_path
        self.functions = []
        self.classes = []

    def visit_FunctionDef(self, node):
        self.functions.append({
            "name": node.name,
            "file": self.file_path,
            "line": node.lineno,
            "has_docstring": ast.get_docstring(node) is not None,
            "parameters": [
                arg.arg for arg in node.args.posonlyargs + node.args.args + node.args.kwonlyargs
            ] + (["*" + node.args.vararg.arg] if node.args.vararg else [])
              + (["**" + node.args.kwarg.arg] if node.args.kwarg else [])
        })

        self.generic_visit(node)

    def visit_AsyncFunctionDef(self, node):
        self.functions.append({
            "name": node.name,
            "file": self.file_path,
            "line": node.lineno,
            "has_docstring": ast.get_docstring(node) is not None,
            "parameters": [
                arg.arg for arg in node.args.posonlyargs + node.args.args + node.args.kwonlyargs
            ] + (["*" + node.args.vararg.arg] if node.args.vararg else [])
              + (["**" + node.args.kwarg.arg] if node.args.kwarg else [])
        })

        self.generic_visit(node)

    def visit_ClassDef(self, node):
        self.classes.append({
            "name": node.name,
            "file": self.file_path,
            "line": node.lineno,
            "has_docstring": ast.get_docstring(node) is not None
        })

        self.generic_visit(node)


def analyze_repository(repo_path, file_type="all"):

    root = Path(repo_path).resolve()

    if not root.is_dir():
        raise ValueError("Repository path is not a directory")

    if file_type not in {"all", "application", "tests"}:
        raise ValueError(
            "file_type must be 'all', 'application', or 'tests'"
        )

    results = {
        "repository": root.name,
        "files": [],
        "application_files": [],
        "test_files": [],
        "functions": [],
        "classes": [],
        "errors": []
    }

    for file in root.rglob("*.py"):

        relative_path = file.relative_to(root)

        if any(
            part in IGNORED_DIRS
            for part in relative_path.parts
        ):
            continue

        # Identify whether this is a test file.
        is_test = (
            any(
                part.lower() in TEST_DIR_NAMES
                for part in relative_path.parts[:-1]
            )
            or file.name.startswith("test_")
            or file.stem.endswith("_test")
        )

        detected_type = "test" if is_test else "application"

        # Apply the requested file filter before parsing.
        if file_type != "all":
            expected_type = (
                "test" if file_type == "tests" else "application"
            )

            if detected_type != expected_type:
                continue

        try:
            source = file.read_text(encoding="utf-8")
            tree = ast.parse(source, filename=str(file))

            analyzer = CodeAnalyzer(str(relative_path))
            analyzer.visit(tree)

            results["files"].append(str(relative_path))

            if is_test:
                results["test_files"].append(str(relative_path))
            else:
                results["application_files"].append(str(relative_path))

            for function in analyzer.functions:
                function["file_type"] = detected_type

            for cls in analyzer.classes:
                cls["file_type"] = detected_type

            results["functions"].extend(analyzer.functions)
            results["classes"].extend(analyzer.classes)

        except (SyntaxError, UnicodeDecodeError, OSError) as error:
            results["errors"].append({
                "file": str(relative_path),
                "error": str(error)
            })

    results["summary"] = {
        "total_files": len(results["files"]),
        "application_files": len(results["application_files"]),
        "test_files": len(results["test_files"]),
        "total_functions": len(results["functions"]),
        "total_classes": len(results["classes"]),
        "documented_functions": sum(
            f["has_docstring"] for f in results["functions"]
        ),
        "undocumented_functions": sum(
            not f["has_docstring"] for f in results["functions"]
        ),
        "documented_classes": sum(
            c["has_docstring"] for c in results["classes"]
        ),
        "undocumented_classes": sum(
            not c["has_docstring"] for c in results["classes"]
        )
    }

    return results
