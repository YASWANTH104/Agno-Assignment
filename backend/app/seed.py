from sqlalchemy import select
from sqlalchemy.orm import Session

from app.data_pipeline import load_dataset_into_database
from app.models import Company


def seed_database(db: Session) -> None:
    if db.scalar(select(Company.id).limit(1)):
        return
    load_dataset_into_database(db)
