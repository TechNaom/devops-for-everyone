import pytest

from greet import greet


def test_greet_returns_expected_message():
    assert greet("DevOps") == "Hello, DevOps! This repo is trunk-based and protected."


def test_greet_rejects_empty_name():
    with pytest.raises(ValueError):
        greet("")


def test_greet_rejects_whitespace_only_name():
    with pytest.raises(ValueError):
        greet("   ")
