from pydantic import BaseModel, field_validator
from typing import Literal
from datetime import datetime


DataTypes = list[Literal["text", "links", "images", "tables"]]


class ScrapeRequest(BaseModel):
    url: str
    data_types: DataTypes = ["text", "links", "images", "tables"]
    timeout: int = 30
    save_to_file: bool = False

    @field_validator("url")
    @classmethod
    def validate_url(cls, v: str) -> str:
        from urllib.parse import urlparse
        parsed = urlparse(v)
        if not all([parsed.scheme, parsed.netloc]):
            raise ValueError("Invalid URL format — must include scheme and domain")
        return v

    @field_validator("timeout")
    @classmethod
    def validate_timeout(cls, v: int) -> int:
        if v < 1 or v > 120:
            raise ValueError("Timeout must be between 1 and 120 seconds")
        return v


class ScrapeMetadata(BaseModel):
    url: str
    timestamp: str
    counts: dict[str, int]


class ScrapeResponse(BaseModel):
    data: dict
    metadata: ScrapeMetadata


class FileSaveResponse(BaseModel):
    filename: str
    filepath: str
    metadata: ScrapeMetadata


class ErrorResponse(BaseModel):
    error: str
    detail: str | None = None
