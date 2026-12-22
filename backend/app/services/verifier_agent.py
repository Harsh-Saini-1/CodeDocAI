import json
from app.services.llm_client import generate_text, VERDICT


def verify_documentation(
    source_code, function_name, docstring, model=None, language="python"
):
    """
    Independently verify generated documentation
    against the original function.
    """

    prompt = f"""
You are a precise {language} documentation verification agent.

Your task is to compare generated documentation against
the actual source code.

FUNCTION NAME:
{function_name}

ORIGINAL SOURCE CODE:
{source_code}

GENERATED DOCUMENTATION:
{docstring}

VERIFICATION REQUIREMENTS:

1. Check that every documented parameter exists in the
   actual function signature.

2. Check whether parameter descriptions match their
   actual usage in the source code.

3. Check whether the documented return behavior matches
   actual return statements.

4. Check whether documented exceptions are explicitly
   raised by the function.

5. Identify functionality that is not supported by code.

6. Do not reject documentation for harmless wording
   differences or equivalent descriptions.

7. Do not confuse function arguments with dictionary
   keys in returned values.

8. Do not invent problems. Every issue must identify
   a specific unsupported or incorrect claim.

9. If a claim is ambiguous, report it as an issue only
   when there is clear evidence of inaccuracy.

10. If documentation is factually correct, approve it.

SCORING:

90-100: Accurate documentation.
70-89: Mostly accurate, minor issues.
40-69: Significant documentation problems.
0-39: Major factual inaccuracies.

IMPORTANT:

A function returning a dictionary with keys "name"
and "email" does not mean those keys are incorrectly
documented as arguments if they also exist as actual
function parameters.

Equivalent descriptions of calculated results must
be accepted.

Return ONLY valid JSON:

{{
    "approved": true,
    "quality_score": 95,
    "issues": [],
    "reason": "Documentation accurately describes the code."
}}
"""

    try:
        verification = json.loads(generate_text(prompt, model, schema=VERDICT))
        if not isinstance(verification, dict):
            raise ValueError("Verifier returned an invalid JSON object.")
        approved = verification.get("approved")
        score = verification.get("quality_score")
        issues = verification.get("issues")
        reason = verification.get("reason")

        if not isinstance(approved, bool):
            raise ValueError("Invalid approval status")

        if (
            not isinstance(score, int)
            or isinstance(score, bool)
            or not 0 <= score <= 100
        ):
            raise ValueError("Invalid quality score")

        if not isinstance(issues, list) or not all(
            isinstance(issue, str) for issue in issues
        ):
            raise ValueError("Invalid issues format")

        if not isinstance(reason, str) or not reason.strip():
            raise ValueError("Invalid verification reason")

        return {
            "approved": approved and not issues,
            "quality_score": score,
            "issues": issues,
            "reason": reason,
        }

    except (KeyError, json.JSONDecodeError, TypeError) as error:
        raise ValueError("Verifier Agent returned an invalid JSON response.") from error
