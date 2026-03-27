"""Common response schemas."""

from pydantic import BaseModel


class ErrorResponse(BaseModel):
    detail: str
    status_code: int


class PaginatedResponse(BaseModel):
    total: int
    page: int
    page_size: int
    results: list
