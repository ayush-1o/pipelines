"""
samples/python_buggy/src/utils.py
-----------------------------------
Intentional bugs for demo:
  • Line 6:  unused import (LINTING F401)
  • Line 15: missing colon in def (SYNTAX)
"""
import os                    # F401: 'os' imported but unused
import sys


def greet(name: str) -> str
    """Return a greeting."""
    return f"Hello, {name}!"


def add(a: int, b: int) -> int:
    """Add two integers."""
    return a + b
