"""
Tests for the buggy python_buggy sample.
These tests should PASS after fixes are applied by the healing agent.
"""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from src.utils     import greet, add
from src.validator import validate_email, validate_age


def test_greet():
    assert greet("RIFT") == "Hello, RIFT!"


def test_add():
    assert add(2, 3) == 5


def test_validate_email_valid():
    assert validate_email("user@example.com") is True


def test_validate_email_invalid():
    assert validate_email("notanemail") is False


def test_validate_age_valid():
    assert validate_age(25) is True


def test_validate_age_invalid():
    assert validate_age(-1) is False
