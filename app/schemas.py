import os
from datetime import datetime, timezone

from pydantic import BaseModel, ConfigDict, Field, HttpUrl, computed_field, field_validator

from .utils import RESERVED


class ShortenRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    original_url: HttpUrl
    custom_alias: str | None = Field(None, pattern=r"^[A-Za-z0-9_-]{1,10}$")
    expires_at: datetime | None = None

    @field_validator("custom_alias")
    @classmethod
    def check_alias(cls, value):
        if value in RESERVED:
            raise ValueError("That alias is reserved by the API.")
        return value

    @field_validator("expires_at")
    @classmethod
    def normalize_expiry(cls, value):
        if value and value.tzinfo:
            return value.astimezone(timezone.utc).replace(tzinfo=None)
        return value


class Stats(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    original_url: str
    short_code: str
    clicks: int
    created_at: datetime
    expires_at: datetime | None

    @field_validator("created_at", "expires_at")
    @classmethod
    def mark_utc(cls, value):
        return value.replace(tzinfo=timezone.utc) if value else None


class ShortUrl(Stats):
    @computed_field
    @property
    def short_url(self) -> str:
        return os.getenv("BASE_URL", "http://127.0.0.1:8000").rstrip("/") + "/" + self.short_code
