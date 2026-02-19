"""
samples/python_buggy/src/validator.py
--------------------------------------
Intentional bug:
  • Line 8: missing colon in def (SYNTAX)
"""


def validate_email(email: str) -> bool
    """Return True if email contains '@'."""
    return "@" in email


def validate_age(age: int) -> bool:
    """Return True if age is between 0 and 150."""
    return 0 <= age <= 150
