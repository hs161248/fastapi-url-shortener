import os

from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

load_dotenv()

engine = create_engine(
    os.environ["DATABASE_URL"],
    pool_pre_ping=True,
    connect_args={"options": "-c timezone=UTC", "connect_timeout": 5},
)


def get_db():
    with Session(engine, expire_on_commit=False) as session:
        yield session
