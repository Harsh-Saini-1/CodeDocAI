import ast
import hashlib
import json
from pathlib import Path

from app.analyzer.parser import function_segment
from app.database.database import cached_review, save_documentation, store_review
from app.services.docstring_generator import (
    IGNORED_DIRS,
    generate_docstring,
    validate_docstring,
)
from app.services.llm_client import configured_model
from app.services.patch import make_patch
from app.services.revision_agent import revise_documentation
from app.services.verifier_agent import verify_documentation

TEST_DIR_NAMES = {"test", "tests"}


def is_test_file(file, relative_path):
    """Determine whether a Python file belongs to the test codebase."""

    return (
        any(part.lower() in TEST_DIR_NAMES for part in relative_path.parts[:-1])
        or file.name.startswith("test_")
        or file.stem.endswith("_test")
    )


def orchestrate_repository_docs(
    repo_path,
    model=None,
    max_items=10,
    file_type="all",
    repository_label=None,
    include_existing=False,
    progress=None,
    target=None,
    regenerate=False,
):
    root = Path(repo_path).resolve()

    if not root.is_dir():
        raise ValueError("Repository path is not a directory")

    if file_type not in {"all", "application", "tests"}:
        raise ValueError("file_type must be 'all', 'application', or 'tests'")

    suggestions = []
    errors = []
    attempted = 0
    repository_name = repository_label or root.name

    for file in sorted(root.rglob("*.py")):
        relative_path = file.relative_to(root)

        if any(part in IGNORED_DIRS for part in relative_path.parts):
            continue

        # Classify the file before reading or parsing it.
        is_test = is_test_file(file, relative_path)

        detected_type = "tests" if is_test else "application"

        # Apply the requested file filter.
        if file_type != "all" and detected_type != file_type:
            continue

        try:
            source = file.read_text(encoding="utf-8")
            tree = ast.parse(source, filename=str(file))
            source_lines = source.encode().split(b"\n")

            for node in ast.walk(tree):
                if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    continue

                if target and (relative_path.as_posix(), node.lineno, node.name) != (
                    target[0].replace("\\", "/"),
                    target[1],
                    target[2],
                ):
                    continue
                existing = ast.get_docstring(node)
                if existing and not include_existing:
                    continue

                if attempted >= max_items:
                    break

                function_source = function_segment(source_lines, node)

                if not function_source:
                    continue

                parameters = [
                    arg.arg
                    for arg in node.args.posonlyargs
                    + node.args.args
                    + node.args.kwonlyargs
                ]

                if node.args.vararg:
                    parameters.append("*" + node.args.vararg.arg)

                if node.args.kwarg:
                    parameters.append("**" + node.args.kwarg.arg)

                # Existing Google-style docstrings are candidates only when
                # static validation finds a signature/exception inconsistency.
                if existing:
                    if not any(
                        line.strip() == "Args:" for line in existing.splitlines()
                    ):
                        continue
                    if validate_docstring(existing, parameters, function_source)[
                        "is_valid"
                    ]:
                        continue
                if len(function_source) > 60_000:
                    errors.append(
                        {
                            "file": str(relative_path),
                            "function": node.name,
                            "error": "Function exceeds the 60,000-character source limit.",
                        }
                    )
                    continue
                attempted += 1
                if progress:
                    progress(f"Reviewing function {attempted} of up to {max_items}")
                try:
                    digest = hashlib.sha256(
                        json.dumps(
                            ["review-v1", model or configured_model(), function_source]
                        ).encode()
                    ).hexdigest()
                    cached = None if regenerate else cached_review(digest)
                    if cached:
                        (
                            docstring,
                            validation,
                            verification,
                            revision_attempts,
                            final_status,
                            quality_status,
                        ) = cached
                    else:
                        # Agent 1: Generate documentation.
                        docstring = generate_docstring(
                            function_source, node.name, parameters, model
                        )

                        revision_attempts = 0

                        # Agent coordination and revision loop.
                        for attempt in range(3):
                            # Agent 2: Static validation.
                            validation = validate_docstring(
                                docstring, parameters, function_source
                            )

                            # Agent 3: Independent verification.
                            verification = verify_documentation(
                                source_code=function_source,
                                function_name=node.name,
                                docstring=docstring,
                                model=model,
                            )

                            if validation["is_valid"] and verification["approved"]:
                                break

                            # Maximum two revisions.
                            if attempt == 2:
                                break

                            # Agent 4: Revise documentation.
                            docstring = revise_documentation(
                                source_code=function_source,
                                function_name=node.name,
                                current_docstring=docstring,
                                validation=validation,
                                verification=verification,
                                model=model,
                            )

                            revision_attempts += 1

                        # Final approval decision.
                        final_status = (
                            "approved"
                            if validation["is_valid"] and verification["approved"]
                            else "needs_revision"
                        )

                        quality_status = (
                            "high"
                            if final_status == "approved"
                            and verification.get("quality_score", 0) >= 85
                            else "review_required"
                        )

                        if final_status == "approved":
                            store_review(
                                digest,
                                [
                                    docstring,
                                    validation,
                                    verification,
                                    revision_attempts,
                                    final_status,
                                    quality_status,
                                ],
                            )
                    suggestion = {
                        "file": str(relative_path),
                        "function": node.name,
                        "line": node.lineno,
                        "file_type": detected_type,
                        "cached": bool(cached),
                        "docstring": docstring,
                        "original_docstring": existing,
                        "source": function_source,
                        "severity": "high" if existing else "medium",
                        "patch": make_patch(relative_path, source, node, docstring)
                        if final_status == "approved"
                        else None,
                        "issue_type": "stale" if existing else "missing",
                        "validation": validation,
                        "verification": verification,
                        "revision_attempts": revision_attempts,
                        "final_status": final_status,
                        "quality_status": quality_status,
                    }

                    # Save generated documentation.
                    database_id = save_documentation(
                        repository=repository_name,
                        file_path=str(relative_path),
                        function_name=node.name,
                        line_number=node.lineno,
                        docstring=docstring,
                        validation_result=validation,
                        verification_result=verification,
                        revision_attempts=revision_attempts,
                        final_status=final_status,
                        quality_status=quality_status,
                    )

                    suggestion["database_id"] = database_id

                    suggestions.append(suggestion)

                except (ConnectionError, ValueError) as error:
                    errors.append(
                        {
                            "file": str(relative_path),
                            "function": node.name,
                            "error": str(error),
                        }
                    )

                    if isinstance(error, ConnectionError):
                        raise

            if attempted >= max_items:
                break

        except ConnectionError:
            raise

        except (RecursionError, SyntaxError, UnicodeDecodeError, OSError) as error:
            errors.append({"file": str(relative_path), "error": str(error)})

    if target and not attempted and not errors:
        raise ValueError(
            "Function changed or no longer needs documentation. Scan again."
        )
    return {
        "repository": repository_name,
        "file_type": file_type,
        "generated_count": len(suggestions),
        "suggestions": suggestions,
        "errors": errors,
    }
