"""ORM models and domain enums for Druve Media lead management."""

import enum
import uuid
from datetime import datetime

from sqlalchemy import DateTime, Enum as SAEnum, String, Uuid, func
from sqlalchemy.orm import Mapped, mapped_column

from database import Base


class LeadSource(str, enum.Enum):
    """Origin channels where a lead can enter the pipeline."""

    WHATSAPP = "WhatsApp"
    INSTAGRAM = "Instagram"
    WEBSITE = "Website"
    MANUAL = "Manual"


class LeadStatus(str, enum.Enum):
    """Lifecycle stages for tracking a lead."""

    NEW = "New"
    CONTACTED = "Contacted"
    CONVERTED = "Converted"
    LOST = "Lost"


class Lead(Base):
    """Database model representing a prospective client lead."""

    __tablename__ = "leads"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        nullable=False,
    )
    name: Mapped[str] = mapped_column(String(150), nullable=False)
    phone: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    email: Mapped[str | None] = mapped_column(String(255), nullable=True)
    source: Mapped[LeadSource] = mapped_column(
        SAEnum(
            LeadSource,
            name="lead_source",
            values_callable=lambda obj: [e.value for e in obj],
        ),
        nullable=False,
    )
    status: Mapped[LeadStatus] = mapped_column(
        SAEnum(
            LeadStatus,
            name="lead_status",
            values_callable=lambda obj: [e.value for e in obj],
        ),
        nullable=False,
        default=LeadStatus.NEW,
        server_default=LeadStatus.NEW.value,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    def __repr__(self) -> str:
        return (
            f"Lead(id={self.id!r}, name={self.name!r}, "
            f"source={self.source.value!r}, status={self.status.value!r})"
        )
