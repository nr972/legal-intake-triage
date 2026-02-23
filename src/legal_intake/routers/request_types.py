from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from legal_intake.database import get_db
from legal_intake.models import RequestType
from legal_intake.schemas import (
    RequestTypeCreate,
    RequestTypeResponse,
    RequestTypeUpdate,
)

router = APIRouter(prefix="/api/request-types", tags=["request-types"])


@router.post("", response_model=RequestTypeResponse, status_code=201)
def create_request_type(
    data: RequestTypeCreate, db: Session = Depends(get_db)
) -> RequestType:
    existing = db.query(RequestType).filter(RequestType.name == data.name).first()
    if existing:
        raise HTTPException(status_code=409, detail="Request type already exists")
    rt = RequestType(name=data.name, description=data.description)
    db.add(rt)
    db.commit()
    db.refresh(rt)
    return rt


@router.get("", response_model=list[RequestTypeResponse])
def list_request_types(
    active_only: bool = True, db: Session = Depends(get_db)
) -> list[RequestType]:
    query = db.query(RequestType)
    if active_only:
        query = query.filter(RequestType.is_active.is_(True))
    return query.order_by(RequestType.name).all()


@router.get("/{request_type_id}", response_model=RequestTypeResponse)
def get_request_type(
    request_type_id: int, db: Session = Depends(get_db)
) -> RequestType:
    rt = db.query(RequestType).filter(RequestType.id == request_type_id).first()
    if not rt:
        raise HTTPException(status_code=404, detail="Request type not found")
    return rt


@router.patch("/{request_type_id}", response_model=RequestTypeResponse)
def update_request_type(
    request_type_id: int,
    data: RequestTypeUpdate,
    db: Session = Depends(get_db),
) -> RequestType:
    rt = db.query(RequestType).filter(RequestType.id == request_type_id).first()
    if not rt:
        raise HTTPException(status_code=404, detail="Request type not found")
    update_data = data.model_dump(exclude_unset=True)
    if "name" in update_data:
        existing = (
            db.query(RequestType)
            .filter(RequestType.name == update_data["name"], RequestType.id != rt.id)
            .first()
        )
        if existing:
            raise HTTPException(status_code=409, detail="Request type name already exists")
    for key, value in update_data.items():
        setattr(rt, key, value)
    db.commit()
    db.refresh(rt)
    return rt


@router.delete("/{request_type_id}", status_code=204)
def delete_request_type(
    request_type_id: int, db: Session = Depends(get_db)
) -> None:
    rt = db.query(RequestType).filter(RequestType.id == request_type_id).first()
    if not rt:
        raise HTTPException(status_code=404, detail="Request type not found")
    rt.is_active = False
    db.commit()
