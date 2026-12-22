
import ast
import json
import re
import textwrap
from app.services.llm_client import generate_text, DOCUMENT, documentation_value
from pathlib import Path
from app.services.verifier_agent import verify_documentation
from app.services.revision_agent import revise_documentation



IGNORED_DIRS = {
    ".git",
    ".venv",
    "venv",
    "__pycache__",
    "node_modules",
    "dist",
    "build"
}


def extract_docstring(generated):
    """
    Extract a docstring whether the model returns:
    1. A complete Python function.
    2. A standalone triple-quoted docstring.
    """

    generated = generated.strip()

    # Remove Markdown fences
    generated = re.sub(r"^```(?:python)?\s*", "", generated)
    generated = re.sub(r"\s*```$", "", generated).strip()

    try:
        tree = ast.parse(generated)

        # Model returned a complete function
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                docstring = ast.get_docstring(node)
                if docstring:
                    return docstring

        # Model returned a standalone docstring
        docstring = ast.get_docstring(tree)

        if docstring:
            return docstring

    except SyntaxError:
        pass

    raise ValueError("Model did not return a valid Python docstring")




def validate_docstring(docstring, parameters, source_code):
    """
    Validate generated documentation against actual source code.
    """

    warnings = []

    actual_parameters = set(parameters) - {"self", "cls"}

    # Extract only the Args section
    args_match = re.search(
        r"^\s*Args:\s*\n(.*?)(?=^\s*[A-Z][a-zA-Z ]*:\s*$|\Z)",
        docstring,
        re.MULTILINE | re.DOTALL
    )

    args_section = args_match.group(1) if args_match else ""

    # Extract documented parameter names only
    documented_parameters = set(
        re.findall(
            r"^\s{4}(\*{0,2}[a-zA-Z_]\w*)\s*(?:\([^)]*\))?:",
            args_section,
            re.MULTILINE
        )
    )

    invalid_parameters = documented_parameters - actual_parameters
    missing_parameters = actual_parameters - documented_parameters

    if invalid_parameters:
        warnings.append(
            f"Unknown documented parameters: {sorted(invalid_parameters)}"
        )

    if missing_parameters:
        warnings.append(
            f"Missing parameter documentation: {sorted(missing_parameters)}"
        )

    # Extract explicit exceptions raised by the source code
    try:
        tree = ast.parse(textwrap.dedent(source_code))
        raised_exceptions = set()

        for node in ast.walk(tree):
            if isinstance(node, ast.Raise) and node.exc:

                if isinstance(node.exc, ast.Call):
                    if isinstance(node.exc.func, ast.Name):
                        raised_exceptions.add(node.exc.func.id)

                elif isinstance(node.exc, ast.Name):
                    raised_exceptions.add(node.exc.id)

        # Extract documented exceptions
        raises_match = re.search(
            r"^\s*Raises:\s*\n(.*?)(?=^\s*[A-Z][a-zA-Z ]*:\s*$|\Z)",
            docstring,
            re.MULTILINE | re.DOTALL
        )

        if raises_match:
            raises_section = raises_match.group(1)

            documented_exceptions = set(
                re.findall(
                    r"^\s{4}([A-Z][a-zA-Z0-9_]*)\s*:",
                    raises_section,
                    re.MULTILINE
                )
            )

            unsupported = documented_exceptions - raised_exceptions

            if unsupported:
                warnings.append(
                    f"Unsupported exception claims: {sorted(unsupported)}"
                )

    except SyntaxError:
        warnings.append("Source code could not be parsed.")

    return {
        "is_valid": len(warnings) == 0,
        "warnings": warnings
    }




def generate_docstring(source_code, function_name, parameters, model):

    prompt = f"""
You are a strict Python documentation engineer.

Return JSON with documentation containing a plain Google-style docstring without surrounding quotes.

Function name: {function_name}

Actual parameters:
{json.dumps(parameters)}

Source code:
{source_code}

STRICT RULES:

1. Describe only behavior directly supported by the code.
2. Never invent functionality, validation or exceptions.
3. Never invent parameter names.
4. Do not invent parameter or return types.
5. Only document exceptions explicitly raised in this function.
6. Include Args only for actual parameters.
7. Include Returns only if the function returns a value.
8. Do not include the function implementation.
9. Do not include Markdown code fences.
10. Use four spaces before each Args entry. Exclude self and cls. Return only JSON.

If behavior is unclear, use conservative wording.
"""

    generated = generate_text(prompt, model, schema=DOCUMENT)
    return documentation_value(generated)


def generate_repository_docs(
    repo_path,
    model=None,
    max_items=10
):
    root = Path(repo_path).resolve()

    if not root.is_dir():
        raise ValueError("Repository path is not a directory")

    suggestions = []
    errors = []

    for file in root.rglob("*.py"):

        if any(part in IGNORED_DIRS for part in file.parts):
            continue

        try:
            source = file.read_text(encoding="utf-8")
            tree = ast.parse(source, filename=str(file))

            for node in ast.walk(tree):

                if not isinstance(
                    node,
                    (ast.FunctionDef, ast.AsyncFunctionDef)
                ):
                    continue

                if ast.get_docstring(node):
                    continue

                if len(suggestions) >= max_items:
                    break

                function_source = ast.get_source_segment(source, node)

                if not function_source:
                    continue

                parameters = [
                    arg.arg for arg in
                    node.args.posonlyargs +
                    node.args.args +
                    node.args.kwonlyargs
                ]

                if node.args.vararg:
                    parameters.append("*" + node.args.vararg.arg)

                if node.args.kwarg:
                    parameters.append("**" + node.args.kwarg.arg)

                try:
                    # Step 1: Generate initial documentation
                    docstring = generate_docstring(
                        function_source,
                        node.name,
                        parameters,
                        model
                    )

                    revision_attempts = 0

                    # Step 2: Validate, verify and revise
                    for attempt in range(3):

                        validation = validate_docstring(
                            docstring,
                            parameters,
                            function_source
                        )

                        verification = verify_documentation(
                            source_code=function_source,
                            function_name=node.name,
                            docstring=docstring,
                            model=model
                        )

                        # Approve only if BOTH agents approve
                        if (
                            validation["is_valid"]
                            and verification["approved"]
                        ):
                            break

                        # Maximum two revision attempts
                        if attempt == 2:
                            break

                        # Step 3: Ask Revision Agent to fix documentation
                        docstring = revise_documentation(
                            source_code=function_source,
                            function_name=node.name,
                            current_docstring=docstring,
                            validation=validation,
                            verification=verification,
                            model=model
                        )

                        revision_attempts += 1

                    # Step 4: Save final result
                    final_status = (
                        "approved"
                        if validation["is_valid"]
                        and verification["approved"]
                        else "needs_revision"
                    )

                    quality_status = (
                        "high"
                        if final_status == "approved"
                        and verification.get("quality_score", 0) >= 85
                        else "review_required"
                    )

                    suggestions.append({
                        "file": str(file.relative_to(root)),
                        "function": node.name,
                        "line": node.lineno,
                        "docstring": docstring,
                        "validation": validation,
                        "verification": verification,
                        "revision_attempts": revision_attempts,
                        "final_status": final_status,
                        "quality_status": quality_status
                    })

                except (ConnectionError, ValueError) as error:

                    errors.append({
                        "file": str(file.relative_to(root)),
                        "function": node.name,
                        "error": str(error)
                    })

                    if isinstance(error, ConnectionError):
                        raise

            if len(suggestions) >= max_items:
                break

        except (SyntaxError, UnicodeDecodeError, OSError) as error:

            errors.append({
                "file": str(file.relative_to(root)),
                "error": str(error)
            })

    return {
        "repository": root.name,
        "generated_count": len(suggestions),
        "suggestions": suggestions,
        "errors": errors
    }
