from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from legal_intake.database import get_db
from legal_intake.models import LegalRequest, RequestStatus, TeamMember
from legal_intake.schemas import (
    LegalRequestCreate,
    LegalRequestResponse,
    LegalRequestUpdate,
)
from legal_intake.services.triage import triage_request

router = APIRouter(prefix="/api/requests", tags=["requests"])


def _to_response(req: LegalRequest) -> LegalRequestResponse:
    return LegalRequestResponse(
        id=req.id,
        title=req.title,
        description=req.description,
        requester_name=req.requester_name,
        requester_email=req.requester_email,
        requester_department=req.requester_department,
        request_type=req.request_type,
        urgency=req.urgency.value if req.urgency else None,
        urgency_reasoning=req.urgency_reasoning,
        extracted_details=req.extracted_details,
        classification_method=req.classification_method,
        status=req.status.value,
        assigned_to=req.assigned_to,
        assigned_member_name=(
            req.assigned_member.name if req.assigned_member else None
        ),
        created_at=req.created_at,
        updated_at=req.updated_at,
        resolved_at=req.resolved_at,
    )


@router.post("", response_model=LegalRequestResponse, status_code=201)
async def create_request(
    data: LegalRequestCreate, db: Session = Depends(get_db)
) -> LegalRequestResponse:
    req = LegalRequest(
        title=data.title,
        description=data.description,
        requester_name=data.requester_name,
        requester_email=data.requester_email,
        requester_department=data.requester_department,
    )
    db.add(req)
    db.commit()
    db.refresh(req)

    # Run triage pipeline (classification, urgency, extraction, routing)
    result = await triage_request(
        title=req.title,
        description=req.description,
        db=db,
    )
    req.request_type = result.classification.request_type
    req.urgency = result.urgency.urgency
    req.urgency_reasoning = result.urgency.reasoning
    req.extracted_details = result.extraction.details
    req.classification_method = result.classification.method
    req.assigned_to = result.assigned_to
    db.commit()
    db.refresh(req)

    return _to_response(req)


@router.get("", response_model=list[LegalRequestResponse])
def list_requests(
    status: str | None = Query(default=None),
    request_type: str | None = Query(default=None),
    assigned_to: int | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
) -> list[LegalRequestResponse]:
    query = db.query(LegalRequest)
    if status:
        query = query.filter(LegalRequest.status == status)
    if request_type:
        query = query.filter(LegalRequest.request_type == request_type)
    if assigned_to is not None:
        query = query.filter(LegalRequest.assigned_to == assigned_to)
    requests = (
        query.order_by(LegalRequest.created_at.desc())
        .offset(offset)
        .limit(limit)
        .all()
    )
    return [_to_response(r) for r in requests]


@router.get("/{request_id}", response_model=LegalRequestResponse)
def get_request(
    request_id: int, db: Session = Depends(get_db)
) -> LegalRequestResponse:
    req = db.query(LegalRequest).filter(LegalRequest.id == request_id).first()
    if not req:
        raise HTTPException(status_code=404, detail="Request not found")
    return _to_response(req)


@router.patch("/{request_id}", response_model=LegalRequestResponse)
def update_request(
    request_id: int,
    data: LegalRequestUpdate,
    db: Session = Depends(get_db),
) -> LegalRequestResponse:
    req = db.query(LegalRequest).filter(LegalRequest.id == request_id).first()
    if not req:
        raise HTTPException(status_code=404, detail="Request not found")

    update_data = data.model_dump(exclude_unset=True)

    if "status" in update_data:
        new_status = update_data["status"]
        # Validate status transition
        valid_statuses = {s.value for s in RequestStatus}
        if new_status not in valid_statuses:
            raise HTTPException(
                status_code=422,
                detail=f"Invalid status. Must be one of: {', '.join(valid_statuses)}",
            )
        req.status = RequestStatus(new_status)
        # Set resolved_at when transitioning to resolved
        if new_status == RequestStatus.RESOLVED.value and req.resolved_at is None:
            req.resolved_at = datetime.now(timezone.utc)

    if "assigned_to" in update_data:
        member_id = update_data["assigned_to"]
        if member_id is not None:
            member = db.query(TeamMember).filter(TeamMember.id == member_id).first()
            if not member:
                raise HTTPException(status_code=404, detail="Team member not found")
        req.assigned_to = member_id

    db.commit()
    db.refresh(req)
    return _to_response(req)
