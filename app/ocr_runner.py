"""Isolated OCR subprocess. Reads document bytes from stdin, emits JSON only."""
import contextlib
import json
import sys

from app.document_processing import MAX_BYTES, extract_pages


def main():
    try:
        content = sys.stdin.buffer.read(MAX_BYTES + 1)
        if len(content) > MAX_BYTES or len(sys.argv) != 2:
            raise ValueError("file_size")
        with contextlib.redirect_stdout(sys.stderr):
            pages = extract_pages(content, sys.argv[1])
        print(json.dumps({"pages": pages}, ensure_ascii=True))
    except Exception as exc:
        code = str(exc) if isinstance(exc, ValueError) and str(exc) in {
            "file_size", "image_dimensions", "unsupported_pdf", "no_text"} else "extraction_failed"
        print(json.dumps({"error": code}))


if __name__ == "__main__":
    main()
