import asyncio
import logging

from sqlalchemy.orm import Session

from legal_intake.models import RequestType
from legal_intake.schemas import (
    ClassificationResult,
    ExtractionResult,
    TriageResult,
    UrgencyResult,
)
from legal_intake.services.classifier import classify_request
from legal_intake.services.extractor import extract_details
from legal_intake.services.router import route_request
from legal_intake.services.urgency import assess_urgency

logger = logging.getLogger(__name__)


async def triage_request(
    title: str,
    description: str,
    db: Session,
) -> TriageResult:
    """Run the full triage pipeline: classify → (urgency + extract) in parallel → route.

    Steps:
    1. Get active request types from DB
    2. Classify the request (needs to complete first — urgency and extraction need the type)
    3. Assess urgency and extract details in parallel
    4. Route to a team member based on classification
    """
    # Get active request type names
    request_types = (
        db.query(RequestType)
        .filter(RequestType.is_active.is_(True))
        .all()
    )
    type_names = [rt.name for rt in request_types]

    if not type_names:
        # No request types configured — return defaults
        return TriageResult(
            classification=ClassificationResult(
                request_type="Uncategorized", confidence=0.0, method="fallback"
            ),
            urgency=UrgencyResult(
                urgency="medium",
                reasoning="No request types configured for classification.",
                method="fallback",
            ),
            extraction=ExtractionResult(details={"summary": title}, method="fallback"),
        )

    # Step 1: Classify (must complete before urgency/extraction)
    classification = await classify_request(title, description, type_names)

    # Step 2: Urgency + extraction in parallel
    urgency_result, extraction_result = await asyncio.gather(
        assess_urgency(title, description, classification.request_type),
        extract_details(title, description, classification.request_type),
    )

    # Step 3: Route based on classification
    assigned_member = route_request(classification.request_type, db)

    return TriageResult(
        classification=classification,
        urgency=urgency_result,
        extraction=extraction_result,
        assigned_to=assigned_member.id if assigned_member else None,
        assigned_member_name=assigned_member.name if assigned_member else None,
    )
