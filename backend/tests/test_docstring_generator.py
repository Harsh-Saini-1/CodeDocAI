
from app.services.docstring_generator import validate_docstring


def test_valid_docstring():
    source_code = """
def add(a, b):
    return a + b
"""

    docstring = """
Add two numbers.

Args:
    a (int): First number.
    b (int): Second number.

Returns:
    int: Sum of both numbers.
"""

    result = validate_docstring(
        docstring,
        ["a", "b"],
        source_code
    )

    assert result["is_valid"] is True
    assert result["warnings"] == []


def test_missing_parameter():
    source_code = """
def multiply(a, b):
    return a * b
"""

    docstring = """
Multiply two numbers.

Args:
    a (int): First number.
"""

    result = validate_docstring(
        docstring,
        ["a", "b"],
        source_code
    )

    assert result["is_valid"] is False
    assert any(
        "Missing parameter documentation" in warning
        for warning in result["warnings"]
    )


def test_unsupported_exception():
    source_code = """
def calculate(a, b):
    return a + b
"""

    docstring = """
Calculate the sum.

Args:
    a (int): First number.
    b (int): Second number.

Raises:
    ValueError: If calculation fails.
"""

    result = validate_docstring(
        docstring,
        ["a", "b"],
        source_code
    )

    assert result["is_valid"] is False
    assert any(
        "Unsupported exception claims" in warning
        for warning in result["warnings"]
    )
