from pathlib import Path
from collections import Counter
from app.services.docstring_generator import validate_docstring
from app.analyzer.languages import (
    source_files,
    language_of,
    parse,
    test_file,
    inspect_symbol,
)


def analyze_repository(repo_path, file_type="all"):

    root = Path(repo_path).resolve()

    if not root.is_dir():
        raise ValueError("Repository path is not a directory")

    if file_type not in {"all", "application", "tests"}:
        raise ValueError("file_type must be 'all', 'application', or 'tests'")

    results = {
        "repository": root.name,
        "files": [],
        "application_files": [],
        "test_files": [],
        "functions": [],
        "classes": [],
        "errors": [],
    }

    languages = Counter()
    for file in source_files(root):
        relative_path = file.relative_to(root)
        lang = language_of(file)
        is_test = test_file(relative_path)
        detected_type = "test" if is_test else "application"

        # Apply the requested file filter before parsing.
        if file_type != "all":
            expected_type = "test" if file_type == "tests" else "application"

            if detected_type != expected_type:
                continue

        try:
            source = file.read_text(encoding="utf-8")
            functions, classes = parse(file, source)
            languages[lang] += 1
            meta = dict(file=str(relative_path), file_type=detected_type, language=lang)
            for symbol in functions:
                issue, warnings = inspect_symbol(symbol, lang, validate_docstring)
                results["functions"].append(
                    dict(
                        **meta,
                        name=symbol.name,
                        line=symbol.lineno,
                        parameters=symbol.parameters,
                        issue=issue,
                        warnings=warnings,
                        supported=symbol.supported,
                        has_docstring=bool(symbol.existing),
                    )
                )
            results["classes"].extend({**meta, **cls} for cls in classes)
            results["files"].append(str(relative_path))
            results["test_files" if is_test else "application_files"].append(
                str(relative_path)
            )
        except (RecursionError, SyntaxError, UnicodeDecodeError, OSError) as error:
            results["errors"].append({"file": str(relative_path), "error": str(error)})

    results["summary"] = {
        "languages": dict(languages),
        "total_files": len(results["files"]),
        "application_files": len(results["application_files"]),
        "test_files": len(results["test_files"]),
        "stale_functions": sum(f["issue"] == "stale" for f in results["functions"]),
        "total_functions": len(results["functions"]),
        "total_classes": len(results["classes"]),
        "documented_functions": sum(f["has_docstring"] for f in results["functions"]),
        "undocumented_functions": sum(
            not f["has_docstring"] for f in results["functions"]
        ),
        "documented_classes": sum(c["has_docstring"] for c in results["classes"]),
        "undocumented_classes": sum(not c["has_docstring"] for c in results["classes"]),
    }

    return results
