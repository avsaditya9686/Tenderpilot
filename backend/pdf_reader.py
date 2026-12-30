"""Short-lived PDF parser. Read bytes from stdin and emit bounded JSON only."""

import json
import contextlib
import io
import os
import resource
import sys
import pymupdf


def read(data):
    pages = []
    total = 0
    with pymupdf.open(stream=data, filetype="pdf") as pdf:
        if not pdf.is_pdf or pdf.needs_pass or len(pdf) > 100 or pdf.embfile_count():
            raise ValueError
        for page in pdf:
            if page.rect.get_area() > 4_000_000:
                raise ValueError
            text = page.get_text().strip()
            if text and page.get_drawings():
                # Preserve original passages and add row-level evidence for ruled tables.
                with contextlib.redirect_stdout(io.StringIO()):
                    for table in page.find_tables(strategy="lines_strict").tables:
                        rows = table.extract()
                        for row in rows:
                            cells = [" ".join((v or "").split()) for v in row]
                            if sum(bool(v) for v in cells) >= 2:
                                text += "\n" + " | ".join(cells)
            if not text and os.getenv("TESSDATA_PREFIX"):
                text = page.get_text(
                    textpage=page.get_textpage_ocr(
                        language="deu+eng", full=True, dpi=180
                    )
                )
            total += len(text)
            if total > 2_000_000:
                raise ValueError
            pages.append(text.replace("\x00", "").strip())
    if not any(pages):
        raise ValueError
    return pages


if __name__ == "__main__":
    resource.setrlimit(resource.RLIMIT_CPU, (45, 50))
    if sys.platform.startswith("linux"):
        resource.setrlimit(resource.RLIMIT_AS, (1024**3, 1024**3))
    try:
        print(json.dumps(read(sys.stdin.buffer.read(12_000_001))))
    except Exception:
        sys.exit(1)
