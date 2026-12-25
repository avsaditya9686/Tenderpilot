"""Opt-in integration check. Uses synthetic data, a temp file store and local Ollama only."""

import os
from tempfile import TemporaryDirectory
import pymupdf

os.environ.update(
    DATABASE_URL="sqlite://",
    PYTHON_DOTENV_DISABLED="1",
    TESSDATA_PREFIX=os.path.abspath("storage/tessdata"),
    ANALYST_TOKEN="a" * 40,
    REVIEWER_TOKEN="r" * 40,
)
from backend.database import SessionLocal, engine
from backend.models import Tender, Base
from backend import evidence
from backend.private import ask


def main():
    Base.metadata.create_all(engine)
    with TemporaryDirectory() as tmp, SessionLocal() as db, pymupdf.open() as pdf:
        evidence.ROOT = evidence.Path(tmp)
        db.add(Tender(id=1, title="Synthetic notice"))
        db.commit()
        pdf.new_page().insert_text((40, 60), "Cloud services")
        for sentence in [
            "Anbieter müssen ISO 27001 nachweisen.",
            "Suppliers must provide insurance.",
        ]:
            with pymupdf.open() as src:
                page = src.new_page(width=550, height=120)
                page.insert_text((30, 60), sentence, fontsize=18)
                scan = pdf.new_page(width=550, height=120)
                scan.insert_image(scan.rect, stream=page.get_pixmap(dpi=180).tobytes())
        evidence.ingest(db, 1, "mixed.pdf", pdf.tobytes())
        rows = evidence.chunks(db, 1)
        print([(r.page_number, r.content) for r in rows], flush=True)
        assert (
            len(rows) == 3
            and "27001" in rows[1].content
            and "insurance" in rows[2].content
        )
        if os.getenv("OLLAMA_MODEL"):
            result = ask(1, "What must suppliers provide for insurance?", False, db)
            print(result["answer"])
            assert (
                "insurance" in result["answer"].lower()
                and result["answer"] in rows[2].content
            )


if __name__ == "__main__":
    main()
