"""Seed the database with sample data for demonstration purposes."""

import json
import logging
from datetime import datetime, timedelta, timezone
from pathlib import Path

from sqlalchemy.orm import Session

from legal_intake.models import (
    LegalRequest,
    RequestStatus,
    RequestType,
    RoutingRule,
    TeamMember,
    UrgencyLevel,
)

logger = logging.getLogger(__name__)

SAMPLE_DIR = Path(__file__).resolve().parent.parent.parent / "data" / "sample"


def seed_database(db: Session) -> bool:
    """Seed the database with sample data if it's empty.

    Returns True if data was seeded, False if data already exists.
    """
    # Check if data already exists
    if db.query(RequestType).first():
        logger.info("Database already has data, skipping seed")
        return False

    logger.info("Seeding database with sample data...")

    # Seed request types
    request_types = _load_json("sample_request_types.json")
    rt_map: dict[str, RequestType] = {}
    for rt_data in request_types:
        rt = RequestType(name=rt_data["name"], description=rt_data["description"])
        db.add(rt)
        db.flush()
        rt_map[rt.name] = rt

    # Seed team members
    team_members = _load_json("sample_team.json")
    member_map: dict[str, TeamMember] = {}
    for tm_data in team_members:
        tm = TeamMember(
            name=tm_data["name"],
            email=tm_data["email"],
            specialties=tm_data["specialties"],
        )
        db.add(tm)
        db.flush()
        member_map[tm.email] = tm

    # Seed routing rules
    routing_rules = _load_json("sample_routing_rules.json")
    for rule_data in routing_rules:
        rt = rt_map.get(rule_data["request_type"])
        tm = member_map.get(rule_data["team_member_email"])
        if rt and tm:
            rule = RoutingRule(
                request_type_id=rt.id,
                team_member_id=tm.id,
                priority=rule_data["priority"],
            )
            db.add(rule)

    db.flush()

    # Seed sample requests
    requests_data = _load_json("sample_requests.json")
    now = datetime.now(timezone.utc)
    for req_data in requests_data:
        days_ago = req_data.get("days_ago", 0)
        created_at = now - timedelta(days=days_ago)
        status_str = req_data.get("status", "new")
        status = RequestStatus(status_str)

        # Determine resolved_at for resolved requests
        resolved_at = None
        if status == RequestStatus.RESOLVED:
            # Simulate 1-3 day resolution time
            resolution_days = min(days_ago, max(1, days_ago // 3))
            resolved_at = created_at + timedelta(days=resolution_days)

        # Use fallback classification for seed data
        from legal_intake.services.classifier import _classify_keywords
        from legal_intake.services.urgency import _assess_keywords

        # Get request type names
        type_names = list(rt_map.keys())
        classification = _classify_keywords(
            req_data["title"], req_data["description"], type_names
        )
        urgency = _assess_keywords(
            req_data["title"], req_data["description"], classification.request_type
        )

        # Find assigned team member via routing
        assigned_to = None
        rt = rt_map.get(classification.request_type)
        if rt:
            # Find routing rule
            rule = (
                db.query(RoutingRule)
                .filter(
                    RoutingRule.request_type_id == rt.id,
                    RoutingRule.is_active.is_(True),
                )
                .order_by(RoutingRule.priority.desc())
                .first()
            )
            if rule:
                assigned_to = rule.team_member_id

        req = LegalRequest(
            title=req_data["title"],
            description=req_data["description"],
            requester_name=req_data["requester_name"],
            requester_email=req_data["requester_email"],
            requester_department=req_data["requester_department"],
            request_type=classification.request_type,
            urgency=UrgencyLevel(urgency.urgency),
            urgency_reasoning=urgency.reasoning,
            extracted_details={"summary": req_data["title"]},
            classification_method="fallback",
            status=status,
            assigned_to=assigned_to,
            created_at=created_at,
            updated_at=created_at,
            resolved_at=resolved_at,
        )
        db.add(req)

    db.commit()
    logger.info("Database seeded successfully with sample data")
    return True


def _load_json(filename: str) -> list[dict]:
    path = SAMPLE_DIR / filename
    if not path.exists():
        logger.warning("Sample data file not found: %s", path)
        return []
    with open(path) as f:
        return json.load(f)
