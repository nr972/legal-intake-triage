from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from legal_intake.database import get_db
from legal_intake.models import RequestType, RoutingRule, TeamMember
from legal_intake.schemas import (
    RoutingRuleCreate,
    RoutingRuleResponse,
    RoutingRuleUpdate,
)

router = APIRouter(prefix="/api/routing-rules", tags=["routing"])


def _to_response(rule: RoutingRule) -> RoutingRuleResponse:
    return RoutingRuleResponse(
        id=rule.id,
        request_type_id=rule.request_type_id,
        team_member_id=rule.team_member_id,
        priority=rule.priority,
        is_active=rule.is_active,
        request_type_name=rule.request_type.name if rule.request_type else None,
        team_member_name=rule.team_member.name if rule.team_member else None,
    )


@router.post("", response_model=RoutingRuleResponse, status_code=201)
def create_routing_rule(
    data: RoutingRuleCreate, db: Session = Depends(get_db)
) -> RoutingRuleResponse:
    # Validate foreign keys exist
    if not db.query(RequestType).filter(RequestType.id == data.request_type_id).first():
        raise HTTPException(status_code=404, detail="Request type not found")
    if not db.query(TeamMember).filter(TeamMember.id == data.team_member_id).first():
        raise HTTPException(status_code=404, detail="Team member not found")

    rule = RoutingRule(
        request_type_id=data.request_type_id,
        team_member_id=data.team_member_id,
        priority=data.priority,
    )
    db.add(rule)
    db.commit()
    db.refresh(rule)
    return _to_response(rule)


@router.get("", response_model=list[RoutingRuleResponse])
def list_routing_rules(
    active_only: bool = True, db: Session = Depends(get_db)
) -> list[RoutingRuleResponse]:
    query = db.query(RoutingRule)
    if active_only:
        query = query.filter(RoutingRule.is_active.is_(True))
    rules = query.order_by(RoutingRule.request_type_id, RoutingRule.priority.desc()).all()
    return [_to_response(r) for r in rules]


@router.put("/{rule_id}", response_model=RoutingRuleResponse)
def update_routing_rule(
    rule_id: int,
    data: RoutingRuleUpdate,
    db: Session = Depends(get_db),
) -> RoutingRuleResponse:
    rule = db.query(RoutingRule).filter(RoutingRule.id == rule_id).first()
    if not rule:
        raise HTTPException(status_code=404, detail="Routing rule not found")
    update_data = data.model_dump(exclude_unset=True)
    if "request_type_id" in update_data:
        if not db.query(RequestType).filter(RequestType.id == update_data["request_type_id"]).first():
            raise HTTPException(status_code=404, detail="Request type not found")
    if "team_member_id" in update_data:
        if not db.query(TeamMember).filter(TeamMember.id == update_data["team_member_id"]).first():
            raise HTTPException(status_code=404, detail="Team member not found")
    for key, value in update_data.items():
        setattr(rule, key, value)
    db.commit()
    db.refresh(rule)
    return _to_response(rule)


@router.delete("/{rule_id}", status_code=204)
def delete_routing_rule(
    rule_id: int, db: Session = Depends(get_db)
) -> None:
    rule = db.query(RoutingRule).filter(RoutingRule.id == rule_id).first()
    if not rule:
        raise HTTPException(status_code=404, detail="Routing rule not found")
    db.delete(rule)
    db.commit()
