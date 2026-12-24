"""SQLAlchemy 2.x query, search, filtering, and pagination helpers for leads."""

from sqlalchemy import func, or_, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from models import Lead, LeadStatus


def _escape_like(term: str) -> str:
    """Escape LIKE wildcards so literal characters match safely."""
    return term.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def list_leads(
    db: Session,
    search: str | None = None,
    status: LeadStatus | None = None,
    page: int = 1,
    limit: int = 10,
) -> tuple[list[Lead], int]:
    """Return a paginated slice of leads and the total filtered count."""
    filters = []

    if search is not None:
        cleaned_search = search.strip()
        if cleaned_search:
            pattern = f"%{_escape_like(cleaned_search)}%"
            filters.append(
                or_(
                    Lead.name.ilike(pattern, escape="\\"),
                    Lead.phone.ilike(pattern, escape="\\"),
                )
            )

    if status is not None:
        filters.append(Lead.status == status)

    try:
        count_stmt = select(func.count()).select_from(Lead)
        if filters:
            count_stmt = count_stmt.where(*filters)
        total = int(db.scalar(count_stmt) or 0)

        items_stmt = select(Lead)
        if filters:
            items_stmt = items_stmt.where(*filters)
        items_stmt = (
            items_stmt.order_by(Lead.created_at.desc(), Lead.id.desc())
            .offset((page - 1) * limit)
            .limit(limit)
        )
        items = list(db.scalars(items_stmt).all())
        return items, total
    except SQLAlchemyError:
        db.rollback()
        raise
