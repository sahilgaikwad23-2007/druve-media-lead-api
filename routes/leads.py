"""FastAPI routes for lead creation, retrieval, search, update, and deletion."""

import math
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status as http_status
from sqlalchemy.orm import Session

import crud_leads
import crud_query
from database import get_db
from models import LeadStatus
from schemas import LeadCreate, LeadListResponse, LeadResponse, LeadUpdate

router = APIRouter(prefix="/leads", tags=["Leads"])


def _lead_not_found() -> HTTPException:
    """Build a consistent 404 exception when a lead UUID is missing."""
    return HTTPException(
        status_code=http_status.HTTP_404_NOT_FOUND,
        detail="Lead not found",
    )


@router.post(
    "",
    response_model=LeadResponse,
    status_code=http_status.HTTP_201_CREATED,
    summary="Create a new lead",
)
def create_lead_endpoint(
    payload: LeadCreate,
    db: Session = Depends(get_db),
) -> LeadResponse:
    """Create and persist a new prospective client lead."""
    lead = crud_leads.create_lead(db, payload)
    return LeadResponse.model_validate(lead)


@router.get(
    "",
    response_model=LeadListResponse,
    status_code=http_status.HTTP_200_OK,
    summary="List leads with search, status filter, and pagination",
)
def list_leads_endpoint(
    search: str | None = None,
    status: LeadStatus | None = None,
    page: int = Query(1, ge=1),
    limit: int = Query(10, ge=1, le=100),
    db: Session = Depends(get_db),
) -> LeadListResponse:
    """Retrieve a paginated list of leads matching optional search and status filters."""
    items, total = crud_query.list_leads(
        db,
        search=search,
        status=status,
        page=page,
        limit=limit,
    )
    total_pages = math.ceil(total / limit) if total > 0 else 0
    return LeadListResponse(
        items=[LeadResponse.model_validate(item) for item in items],
        total=total,
        page=page,
        limit=limit,
        total_pages=total_pages,
    )


@router.get(
    "/{lead_id}",
    response_model=LeadResponse,
    status_code=http_status.HTTP_200_OK,
    summary="Get a single lead by ID",
)
def get_lead_endpoint(
    lead_id: UUID,
    db: Session = Depends(get_db),
) -> LeadResponse:
    """Fetch a single lead by UUID or return 404 if not found."""
    lead = crud_leads.get_lead_by_id(db, lead_id)
    if lead is None:
        raise _lead_not_found()
    return LeadResponse.model_validate(lead)


@router.patch(
    "/{lead_id}",
    response_model=LeadResponse,
    status_code=http_status.HTTP_200_OK,
    summary="Partially update a lead",
)
def update_lead_endpoint(
    lead_id: UUID,
    payload: LeadUpdate,
    db: Session = Depends(get_db),
) -> LeadResponse:
    """Partially update an existing lead by UUID or return 404 if not found."""
    lead = crud_leads.update_lead(db, lead_id, payload)
    if lead is None:
        raise _lead_not_found()
    return LeadResponse.model_validate(lead)


@router.delete(
    "/{lead_id}",
    status_code=http_status.HTTP_204_NO_CONTENT,
    summary="Delete a lead",
)
def delete_lead_endpoint(
    lead_id: UUID,
    db: Session = Depends(get_db),
) -> Response:
    """Delete a lead by UUID or return 404 if not found."""
    deleted = crud_leads.delete_lead(db, lead_id)
    if not deleted:
        raise _lead_not_found()
    return Response(status_code=http_status.HTTP_204_NO_CONTENT)
