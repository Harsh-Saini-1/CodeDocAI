from app.services.revision_agent import revise_documentation

from app.services.docstring_generator import validate_docstring
source_code = """
def calculate_discount(price, discount):
    return price - (price * discount / 100)
"""

current_docstring = """
Calculate the discounted price of an item.

Args:
    price (float): The original price of the item.
    discount (float): The discount percentage to be applied.

Returns:
    float: The discounted price of the item.

Raises:
    ValueError: If the discount is not a valid percentage.
"""

validation = {
    "is_valid": False,
    "warnings": ["Unsupported exception claims: ['ValueError']"]
}

verification = {
    "approved": False,
    "quality_score": 0,
    "issues": ["Unsupported exception claim"],
    "reason": "The function does not explicitly raise ValueError."
}

revised_docstring = revise_documentation(
    source_code=source_code,
    function_name="calculate_discount",
    current_docstring=current_docstring,
    validation=validation,
    verification=verification
)

print("\nREVISED DOCUMENTATION:\n")
print(revised_docstring)
print("\nSTATIC VALIDATION RESULT:\n")

result = validate_docstring(
    revised_docstring,
    ["price", "discount"],
    source_code
)

print(result)