"""Pure SQLAlchemy 2.x CRUD operations for Lead records."""

from uuid import UUID

from sqlalchemy import func
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from models import Lead
from schemas import LeadCreate, LeadUpdate


def create_lead(db: Session, payload: LeadCreate) -> Lead:
    """Persist a new lead and return the refreshed ORM instance."""
    lead = Lead(**payload.model_dump())
    try:
        db.add(lead)
        db.commit()
        db.refresh(lead)
        return lead
    except SQLAlchemyError:
        db.rollback()
        raise


def get_lead_by_id(db: Session, lead_id: UUID) -> Lead | None:
    """Fetch a single lead by UUID, or return None if not found."""
    try:
        return db.get(Lead, lead_id)
    except SQLAlchemyError:
        db.rollback()
        raise


def update_lead(db: Session, lead_id: UUID, payload: LeadUpdate) -> Lead | None:
    """Apply partial updates to an existing lead and return it, or None if missing."""
    lead = get_lead_by_id(db, lead_id)
    if lead is None:
        return None

    updates = payload.model_dump(exclude_unset=True)
    if not updates:
        return lead

    for field, value in updates.items():
        setattr(lead, field, value)
    lead.updated_at = func.now()

    try:
        db.commit()
        db.refresh(lead)
        return lead
    except SQLAlchemyError:
        db.rollback()
        raise


def delete_lead(db: Session, lead_id: UUID) -> bool:
    """Delete a lead by UUID; return True if deleted or False if missing."""
    lead = get_lead_by_id(db, lead_id)
    if lead is None:
        return False

    try:
        db.delete(lead)
        db.commit()
        return True
    except SQLAlchemyError:
        db.rollback()
        raise
