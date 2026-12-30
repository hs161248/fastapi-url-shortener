from typing import Annotated

from fastapi import Depends, FastAPI, Query, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, RedirectResponse
from sqlalchemy.exc import OperationalError, SQLAlchemyError
from sqlalchemy.orm import Session

from . import crud
from .database import get_db
from .schemas import ShortenRequest, ShortUrl, Stats

app = FastAPI(title="URL Shortener")
@app.get("/")
def home():
    return {
        "message": "URL Shortener API is running",
        "documentation": "/docs",
        "status": "online"
    }
Database = Annotated[Session, Depends(get_db)]


@app.exception_handler(RequestValidationError)
async def validation_error(request: Request, exc: RequestValidationError):
    error = exc.errors()[0]
    field = error["loc"][-1]
    message = f"{field}: {error['msg']}"
    if field == "original_url":
        message = "Provide a valid HTTP or HTTPS URL, for example https://example.com."
    elif field == "custom_alias" and error["type"] == "string_pattern_mismatch":
        message = "Use 1–10 letters, digits, underscores or hyphens for the alias."
    return JSONResponse({"detail": message}, status_code=422)


@app.exception_handler(SQLAlchemyError)
async def database_error(request: Request, exc: SQLAlchemyError):
    if isinstance(exc, OperationalError):
        return JSONResponse(
            {"detail": "Cannot reach PostgreSQL. Check the server and DATABASE_URL."},
            status_code=503,
        )
    return JSONResponse(
        {"detail": "Database operation failed. Check that schema.sql was applied."},
        status_code=500,
    )


@app.post("/shorten", response_model=ShortUrl, status_code=201)
def shorten(data: ShortenRequest, db: Database):
    return crud.create_url(db, data)


@app.get("/stats/{short_code}", response_model=Stats)
def stats(short_code: str, db: Database):
    return crud.find_url(db, short_code)


@app.get("/urls", response_model=list[ShortUrl])
def urls(db: Database, skip: int = Query(0, ge=0), limit: int = Query(20, ge=1, le=100)):
    return crud.list_urls(db, skip, limit)


@app.delete("/urls/{short_code}", status_code=204)
def remove(short_code: str, db: Database):
    crud.delete_url(db, short_code)
    return Response(status_code=204)


@app.get("/{short_code}", response_class=RedirectResponse, status_code=307)
def redirect(short_code: str, db: Database):
    return RedirectResponse(crud.record_click(db, short_code), status_code=307)
