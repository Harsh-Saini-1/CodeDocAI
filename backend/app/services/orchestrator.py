import time
from app.services.llm_client import metrics
import hashlib
import json
from pathlib import Path

from app.analyzer.languages import (
    source_files,
    test_file,
    parse,
    language_of,
    inspect_symbol,
    validate_comment,
    STYLES,
)
from app.services.comment_agent import write_comment
from app.database.database import cached_review, save_documentation, store_review
from app.services.docstring_generator import (
    generate_docstring,
    validate_docstring,
)
from app.services.llm_client import configured_model
from app.services.patch import make_patch
from app.services.revision_agent import revise_documentation
from app.services.verifier_agent import verify_documentation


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

    for file in source_files(root):
        relative_path = file.relative_to(root)
        language = language_of(file)
        python = language == "python"
        is_test = test_file(relative_path)
        detected_type = "tests" if is_test else "application"

        # Apply the requested file filter.
        if file_type != "all" and detected_type != file_type:
            continue

        try:
            source = file.read_text(encoding="utf-8")
            functions, _ = parse(file, source)
            for node in functions:
                if target and (relative_path.as_posix(), node.lineno, node.name) != (
                    target[0].replace("\\", "/"),
                    target[1],
                    target[2],
                ):
                    continue
                existing = node.existing
                if existing and not include_existing:
                    continue
                if attempted >= max_items:
                    break
                if not node.supported:
                    errors.append(
                        {
                            "file": str(relative_path),
                            "function": node.name,
                            "error": "Destructured parameters need manual review.",
                        }
                    )
                    continue
                function_source = node.code
                parameters = node.parameters
                issue, _ = inspect_symbol(node, language, validate_docstring)
                if not issue:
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
                            [
                                "review-v4",
                                language,
                                model or configured_model(),
                                function_source,
                                existing,
                            ]
                        ).encode()
                    ).hexdigest()
                    start = time.perf_counter()
                    before = dict(metrics.get() or {})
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
                        docstring = (
                            generate_docstring(
                                function_source, node.name, parameters, model
                            )
                            if python
                            else write_comment(language, node, model)
                        )

                        revision_attempts = 0

                        # Agent coordination and revision loop.
                        for attempt in range(3):
                            # Agent 2: Static validation.
                            validation = (
                                validate_docstring(
                                    docstring, parameters, function_source
                                )
                                if python
                                else validate_comment(docstring, parameters, language)
                            )

                            # Agent 3: Independent verification.
                            verification = verify_documentation(
                                source_code=function_source,
                                function_name=node.name,
                                docstring=docstring,
                                model=model,
                                language=language,
                            )

                            if validation["is_valid"] and verification["approved"]:
                                break

                            # Maximum two revisions.
                            if attempt == 2:
                                break

                            # Agent 4: Revise documentation.
                            docstring = (
                                revise_documentation(
                                    source_code=function_source,
                                    function_name=node.name,
                                    current_docstring=docstring,
                                    validation=validation,
                                    verification=verification,
                                    model=model,
                                )
                                if python
                                else write_comment(
                                    language,
                                    node,
                                    model,
                                    (docstring, validation, verification),
                                )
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
                    cost = {
                        key: (metrics.get() or {}).get(key, 0) - before.get(key, 0)
                        for key in ("calls", "tokens", "latency_ms")
                    }
                    cost["elapsed_ms"] = round((time.perf_counter() - start) * 1000)
                    suggestion = {
                        "usage": cost,
                        "model": model or configured_model(),
                        "file": str(relative_path),
                        "function": node.name,
                        "line": node.lineno,
                        "file_type": detected_type,
                        "language": language,
                        "style": STYLES[language],
                        "cached": bool(cached),
                        "docstring": docstring,
                        "original_docstring": existing,
                        "source": function_source,
                        "severity": "high" if existing else "medium",
                        "patch": make_patch(
                            relative_path,
                            source,
                            node.syntax if python else node,
                            docstring,
                        )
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
                        language=language,
                        model=model or configured_model(),
                        evaluation={
                            "usage": cost,
                            "cached": bool(cached),
                            "style": STYLES[language],
                            "issue": issue,
                            "version": "review-v4",
                        },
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
