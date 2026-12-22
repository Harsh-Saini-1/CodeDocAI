
from app.services.revision_agent import revise_documentation


def test_revision_removes_unsupported_exception(monkeypatch):

    def mock_generate(*args, **kwargs):
        return '"""Calculate the discounted price.\n\nArgs:\n    price: Original price.\n    discount: Discount percentage.\n\nReturns:\n    Final discounted price.\n"""'

    monkeypatch.setattr("app.services.revision_agent.generate_text", mock_generate)

    source_code = """
def calculate_discount(price, discount):
    return price - (price * discount / 100)
"""

    current_docstring = """
Calculate the discounted price.

Raises:
    ValueError: If discount is invalid.
"""

    validation = {
        "is_valid": False,
        "warnings": [
            "Unsupported exception claims: ['ValueError']"
        ]
    }

    verification = {
        "approved": False,
        "quality_score": 0,
        "issues": ["Unsupported exception claim"],
        "reason": "No ValueError is raised."
    }

    result = revise_documentation(
        source_code=source_code,
        function_name="calculate_discount",
        current_docstring=current_docstring,
        validation=validation,
        verification=verification
    )

    assert "ValueError" not in result
    assert "Args:" in result
    assert "Returns:" in result
