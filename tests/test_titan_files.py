from aimax.titan_files import extract_text, UnsupportedFileType


def test_extract_plain_text_and_truncation():
    result = extract_text("note.txt", "text/plain", "سلام AIMAX".encode())
    assert "سلام AIMAX" in result["text"]
    assert result["format"] == "txt"
    assert result["truncated"] is False


def test_reject_unsupported_and_oversized_files():
    try:
        extract_text("archive.zip", "application/zip", b"data")
    except UnsupportedFileType:
        pass
    else:
        raise AssertionError("zip must not be treated as text")

    try:
        extract_text("huge.txt", "text/plain", b"x" * (20 * 1024 * 1024 + 1))
    except ValueError:
        pass
    else:
        raise AssertionError("oversized file must be rejected")
