
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import declarative_base, sessionmaker


DATABASE_URL = "sqlite:///./leads.db"


engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False}
)


SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine
)


Base = declarative_base()


def get_db():
    db = SessionLocal()

    try:
        yield db

    finally:
        db.close()


def init_db():
    from app import models

    # Create tables if they do not already exist.
    Base.metadata.create_all(bind=engine)

    # Check existing lead table columns.
    inspector = inspect(engine)

    lead_columns = {
        column["name"]
        for column in inspector.get_columns("leads")
    }

    # Add the new Instagram sender ID column if missing.
    if "instagram_sender_id" not in lead_columns:

        with engine.begin() as connection:

            connection.execute(
                text(
                    "ALTER TABLE leads "
                    "ADD COLUMN instagram_sender_id VARCHAR(150)"
                )
            )
