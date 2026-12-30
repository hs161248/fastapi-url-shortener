from fastapi import HTTPException
from sqlalchemy import delete, func, or_, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from .models import Url
from .schemas import ShortenRequest
from .utils import generate_code


def create_url(db: Session, data: ShortenRequest) -> Url:
    for _ in range(5):
        statement = (
            insert(Url)
            .values(
                original_url=str(data.original_url),
                short_code=data.custom_alias or generate_code(),
                expires_at=data.expires_at,
            )
            .on_conflict_do_nothing(index_elements=[Url.short_code])
            .returning(Url)
        )
        url = db.scalar(statement)
        if url:
            db.commit()
            return url
        if data.custom_alias:
            raise HTTPException(409, "That alias is taken. Try another one.")
    raise HTTPException(503, "Could not allocate a short code. Please retry.")


def find_url(db: Session, code: str) -> Url:
    url = db.scalar(select(Url).where(Url.short_code == code))
    if not url:
        raise HTTPException(404, "Short link not found.")
    return url


def record_click(db: Session, code: str) -> str:
    # Let PostgreSQL check expiration and count the visit in the same write.
    statement = (
        update(Url)
        .where(
            Url.short_code == code,
            or_(Url.expires_at.is_(None), Url.expires_at > func.clock_timestamp()),
        )
        .values(clicks=Url.clicks + 1)
        .returning(Url.original_url)
    )
    destination = db.scalar(statement)
    if destination is None:
        find_url(db, code)
        raise HTTPException(410, "This short link has expired.")
    db.commit()
    return destination


def list_urls(db: Session, skip: int, limit: int):
    return db.scalars(select(Url).order_by(Url.id.desc()).offset(skip).limit(limit)).all()


def delete_url(db: Session, code: str):
    result = db.execute(delete(Url).where(Url.short_code == code))
    if not result.rowcount:
        raise HTTPException(404, "Short link not found.")
    db.commit()
