import ast
from app.services.llm_client import generate_text, DOCUMENT, documentation_value


def _extract_docstring(generated_text: str) -> str:
    """Extract a docstring from the model's response."""
    text = generated_text.strip()

    # Remove Markdown code fences if the model adds them.
    if text.startswith("```"):
        lines = text.splitlines()
        if lines[-1].strip() == "```":
            text = "\n".join(lines[1:-1]).strip()

    # Handle a complete function returned by the model.
    try:
        tree = ast.parse(text)
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                docstring = ast.get_docstring(node)
                if docstring:
                    return docstring
    except SyntaxError:
        pass

    # Handle a standalone triple-quoted docstring.
    try:
        value = ast.literal_eval(text)
        if isinstance(value, str):
            return value
    except (ValueError, SyntaxError):
        pass

    raise ValueError("The model did not return a valid Python docstring.")


def revise_documentation(
    source_code: str,
    function_name: str,
    current_docstring: str,
    validation: dict,
    verification: dict,
    model: str | None = None,
) -> str:
    """Revise a generated docstring using validation and verifier feedback."""

    prompt = f"""
You are a Python documentation revision agent.

Revise the existing docstring so that it accurately describes the source code.

SOURCE CODE:
{source_code}

FUNCTION NAME:
{function_name}

CURRENT DOCSTRING:
{current_docstring}

STATIC VALIDATION FEEDBACK:
{validation}

INDEPENDENT VERIFIER FEEDBACK:
{verification}


STRICT RULES:
1. Static validation feedback has priority over AI verifier approval.
2. Every static validation warning MUST be corrected.
3. If an exception claim is unsupported by the source code, remove it from the docstring.
4. Never invent exceptions, parameters, return values, or side effects.
5. Document every function parameter accurately.
6. Do not confuse dictionary keys with function parameters.
7. Preserve correct information from the existing docstring.
8. Do not include a Raises section unless the source code supports it.
9. Return JSON with documentation containing plain Google-style documentation without surrounding quotes.
10. Do not return explanations or Markdown code fences.
"""

    generated_text = generate_text(prompt, model, temperature=0.1, schema=DOCUMENT)
    if generated_text.lstrip().startswith('"""'):
        return _extract_docstring(generated_text)
    return documentation_value(generated_text)
