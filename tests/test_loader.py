import pytest

from email_agent.document_loader import extract_text


def test_text_file():
    assert extract_text("a.md", b"hello") == "hello"


def test_unsupported_type():
    with pytest.raises(ValueError):
        extract_text("a.exe", b"x")
