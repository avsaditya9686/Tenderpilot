import time, logging
from sqlalchemy import select
from opentelemetry import trace
from backend.database import SessionLocal
from backend.workspace_models import Run
from backend.assessment import assess
from backend.telemetry import setup


def process():
    # Transaction lock releases on crash. Assessment has no external writes.
    with SessionLocal.begin() as db:
        run = db.scalar(
            select(Run)
            .filter_by(status="queued")
            .order_by(Run.id)
            .with_for_update(skip_locked=True)
            .limit(1)
        )
        if not run:
            return False
        run.attempts += 1
        with trace.get_tracer("pilot").start_as_current_span("assessment") as span:
            span.set_attribute("run.id", run.id)
            try:
                run.report = assess(run.snapshot)
                run.status = "review"
            except Exception:
                logging.exception("Run %d failed", run.id)
                if run.attempts >= 3:
                    run.status = "failed"
        return True


if __name__ == "__main__":
    setup()
    while True:
        try:
            time.sleep(0.2 if process() else 2)
        except Exception:
            logging.exception("Worker unavailable")
            time.sleep(5)
