from sqlalchemy.orm import Session

from legal_intake.models import RequestType, RoutingRule, TeamMember
from legal_intake.services.router import route_request


def _setup(db: Session) -> tuple[RequestType, TeamMember]:
    """Create a request type, team member, and routing rule."""
    rt = RequestType(name="Contract review", description="Review contracts")
    db.add(rt)
    db.flush()

    tm = TeamMember(name="Sarah Chen", email="sarah@example.com")
    db.add(tm)
    db.flush()

    rule = RoutingRule(request_type_id=rt.id, team_member_id=tm.id, priority=10)
    db.add(rule)
    db.flush()

    return rt, tm


def test_route_request_match(db_session: Session):
    rt, tm = _setup(db_session)
    result = route_request("Contract review", db_session)
    assert result is not None
    assert result.id == tm.id
    assert result.name == "Sarah Chen"


def test_route_request_no_match(db_session: Session):
    _setup(db_session)
    result = route_request("Employment matter", db_session)
    assert result is None


def test_route_request_inactive_rule(db_session: Session):
    rt, tm = _setup(db_session)
    # Deactivate the rule
    rule = db_session.query(RoutingRule).first()
    rule.is_active = False
    db_session.flush()

    result = route_request("Contract review", db_session)
    assert result is None


def test_route_request_inactive_member(db_session: Session):
    rt, tm = _setup(db_session)
    tm.is_active = False
    db_session.flush()

    result = route_request("Contract review", db_session)
    assert result is None


def test_route_request_priority(db_session: Session):
    rt = RequestType(name="NDA request")
    db_session.add(rt)
    db_session.flush()

    tm1 = TeamMember(name="Low Priority", email="low@example.com")
    tm2 = TeamMember(name="High Priority", email="high@example.com")
    db_session.add_all([tm1, tm2])
    db_session.flush()

    rule1 = RoutingRule(request_type_id=rt.id, team_member_id=tm1.id, priority=5)
    rule2 = RoutingRule(request_type_id=rt.id, team_member_id=tm2.id, priority=10)
    db_session.add_all([rule1, rule2])
    db_session.flush()

    result = route_request("NDA request", db_session)
    assert result is not None
    assert result.name == "High Priority"
