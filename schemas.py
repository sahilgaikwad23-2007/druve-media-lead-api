"""Pydantic v2 request and response schemas for the Lead Management API."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from models import LeadSource, LeadStatus


def _strip_if_str(value: object) -> object:
    """Trim leading and trailing whitespace when input is a string."""
    if isinstance(value, str):
        return value.strip()
    return value


class LeadCreate(BaseModel):
    """Request schema for creating a new lead."""

    name: str = Field(..., min_length=1, max_length=150)
    phone: str = Field(..., min_length=1, max_length=20)
    email: EmailStr | None = Field(default=None, max_length=255)
    source: LeadSource
    status: LeadStatus = LeadStatus.NEW

    @field_validator("name", "phone", "email", mode="before")
    @classmethod
    def strip_text_fields(cls, value: object) -> object:
        """Strip surrounding whitespace from text fields before validation."""
        return _strip_if_str(value)


class LeadUpdate(BaseModel):
    """Request schema for partial PATCH updates to an existing lead."""

    name: str | None = Field(default=None, min_length=1, max_length=150)
    phone: str | None = Field(default=None, min_length=1, max_length=20)
    email: EmailStr | None = Field(default=None, max_length=255)
    source: LeadSource | None = None
    status: LeadStatus | None = None

    @field_validator("name", "phone", "source", "status", mode="before")
    @classmethod
    def reject_explicit_null(cls, value: object) -> object:
        """Reject explicit JSON null values on non-nullable fields."""
        if value is None:
            raise ValueError("Field cannot be null")
        return value

    @field_validator("name", "phone", "email", mode="before")
    @classmethod
    def strip_text_fields(cls, value: object) -> object:
        """Strip surrounding whitespace from text fields before validation."""
        return _strip_if_str(value)


class LeadResponse(BaseModel):
    """Response schema representing a serialized lead record."""

    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    phone: str
    email: str | None
    source: LeadSource
    status: LeadStatus
    created_at: datetime
    updated_at: datetime


class LeadListResponse(BaseModel):
    """Paginated response wrapper for lead listings."""

    items: list[LeadResponse]
    total: int
    page: int
    limit: int
    total_pages: int
