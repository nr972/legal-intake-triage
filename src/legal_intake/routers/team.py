from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from legal_intake.database import get_db
from legal_intake.models import TeamMember
from legal_intake.schemas import (
    TeamMemberCreate,
    TeamMemberResponse,
    TeamMemberUpdate,
)

router = APIRouter(prefix="/api/team", tags=["team"])


@router.post("", response_model=TeamMemberResponse, status_code=201)
def create_team_member(
    data: TeamMemberCreate, db: Session = Depends(get_db)
) -> TeamMember:
    existing = db.query(TeamMember).filter(TeamMember.email == data.email).first()
    if existing:
        raise HTTPException(status_code=409, detail="Team member with this email already exists")
    member = TeamMember(
        name=data.name,
        email=data.email,
        specialties=data.specialties,
    )
    db.add(member)
    db.commit()
    db.refresh(member)
    return member


@router.get("", response_model=list[TeamMemberResponse])
def list_team_members(
    active_only: bool = True, db: Session = Depends(get_db)
) -> list[TeamMember]:
    query = db.query(TeamMember)
    if active_only:
        query = query.filter(TeamMember.is_active.is_(True))
    return query.order_by(TeamMember.name).all()


@router.get("/{member_id}", response_model=TeamMemberResponse)
def get_team_member(
    member_id: int, db: Session = Depends(get_db)
) -> TeamMember:
    member = db.query(TeamMember).filter(TeamMember.id == member_id).first()
    if not member:
        raise HTTPException(status_code=404, detail="Team member not found")
    return member


@router.patch("/{member_id}", response_model=TeamMemberResponse)
def update_team_member(
    member_id: int,
    data: TeamMemberUpdate,
    db: Session = Depends(get_db),
) -> TeamMember:
    member = db.query(TeamMember).filter(TeamMember.id == member_id).first()
    if not member:
        raise HTTPException(status_code=404, detail="Team member not found")
    update_data = data.model_dump(exclude_unset=True)
    if "email" in update_data:
        existing = (
            db.query(TeamMember)
            .filter(TeamMember.email == update_data["email"], TeamMember.id != member.id)
            .first()
        )
        if existing:
            raise HTTPException(status_code=409, detail="Email already in use by another team member")
    for key, value in update_data.items():
        setattr(member, key, value)
    db.commit()
    db.refresh(member)
    return member


@router.delete("/{member_id}", status_code=204)
def delete_team_member(
    member_id: int, db: Session = Depends(get_db)
) -> None:
    member = db.query(TeamMember).filter(TeamMember.id == member_id).first()
    if not member:
        raise HTTPException(status_code=404, detail="Team member not found")
    member.is_active = False
    db.commit()
