from sqlalchemy.orm import Session

from legal_intake.models import RequestType, RoutingRule, TeamMember


def route_request(request_type_name: str, db: Session) -> TeamMember | None:
    """Find the best team member to handle a request based on routing rules.

    Looks up active routing rules for the given request type name,
    ordered by priority (highest first). Returns the team member from
    the highest-priority matching rule, or None if no rule matches.
    """
    # Find the request type by name
    request_type = (
        db.query(RequestType)
        .filter(RequestType.name == request_type_name, RequestType.is_active.is_(True))
        .first()
    )
    if not request_type:
        return None

    # Find the highest-priority active rule for this type
    rule = (
        db.query(RoutingRule)
        .filter(
            RoutingRule.request_type_id == request_type.id,
            RoutingRule.is_active.is_(True),
        )
        .order_by(RoutingRule.priority.desc())
        .first()
    )
    if not rule:
        return None

    # Return the team member if they're active
    member = (
        db.query(TeamMember)
        .filter(TeamMember.id == rule.team_member_id, TeamMember.is_active.is_(True))
        .first()
    )
    return member
