from app.celery_app import celery_app
from app.db import SessionLocal
from app.orchestration import run_close_cycle_sync


@celery_app.task(name="app.tasks.run_close_cycle_task")
def run_close_cycle_task() -> None:
    db = SessionLocal()
    try:
        run_close_cycle_sync(db)
    finally:
        db.close()

