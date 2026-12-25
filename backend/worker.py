import time, logging
from sqlalchemy import select
from opentelemetry import trace
from backend.database import SessionLocal
from backend.workspace_models import Run
from backend.assessment import advance
from backend.telemetry import setup


def step(rid=None):
    # Transaction lock releases on crash. Assessment has no external writes.
    with SessionLocal.begin() as db:
        query = select(Run)
        if rid is not None:
            query = query.where(Run.id == rid)
        run = db.scalar(
            query.filter_by(status="queued")
            .order_by(Run.id)
            .with_for_update(skip_locked=True)
            .limit(1)
        )
        if not run:
            return False
        if not run.attempts:
            run.attempts = 1
        with trace.get_tracer("pilot").start_as_current_span("assessment") as span:
            span.set_attribute("run.id", run.id)
            try:
                span.set_attribute("run.stage", run.stage)
                progress = advance(run.snapshot, run.checkpoint)
                if progress["next"] == "review":
                    run.report = progress["state"]
                    run.checkpoint = None
                    run.status = "review"
                else:
                    run.checkpoint = progress
                    return run.id
            except Exception:
                logging.exception("Run %d failed", run.id)
                if run.attempts >= 3:
                    run.status = "failed"
                else:
                    run.attempts += 1
        return True


def process():
    result = step()
    while type(result) is int:
        result = step(result)
    return result


if __name__ == "__main__":
    setup()
    while True:
        try:
            time.sleep(0.2 if process() else 2)
        except Exception:
            logging.exception("Worker unavailable")
            time.sleep(5)
