# pydantic schema
import re
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, HttpUrl, field_validator

RESERVED_SHORT_CODES = {
    "urls",
    "shorten",
    "analytics",
    "health",
    "docs",
    "redoc",
    "openapi.json",
    "static",
    "favicon.ico",
}

SHORT_CODE_PATTERN = re.compile(r"^[a-zA-Z0-9_-]{3,20}$")


class URLRequest(BaseModel):
    original_url: HttpUrl
    custom_code: Optional[str] = None
    expires_at: Optional[datetime] = None

    @field_validator("custom_code")
    @classmethod
    def validate_custom_code(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return None

        cleaned = value.strip()
        if not cleaned:
            return None

        if not SHORT_CODE_PATTERN.match(cleaned):
            raise ValueError(
                "Custom short code must be 3-20 characters and contain only letters, numbers, hyphens, or underscores."
            )

        if cleaned.lower() in RESERVED_SHORT_CODES:
            raise ValueError(
                f"'{cleaned}' is a reserved route and cannot be used as a short code."
            )

        return cleaned

    @field_validator("expires_at")
    @classmethod
    def validate_expires_at(cls, value: Optional[datetime]) -> Optional[datetime]:
        if value is None:
            return None

        # Normalize timezone-aware datetimes to local naive time to match MySQL NOW()
        if value.tzinfo is not None:
            value = value.astimezone().replace(tzinfo=None)

        if value <= datetime.now():
            raise ValueError("Expiration date must be in the future.")

        return value


class URLResponse(BaseModel):
    original_url: str
    short_code: str
    short_url: str
    expires_at: Optional[datetime] = None
