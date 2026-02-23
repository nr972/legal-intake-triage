from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlalchemy.orm import Session

from legal_intake.database import get_db
from legal_intake.models import LegalRequest, RequestStatus
from legal_intake.schemas import CycleTimeStats, DashboardStats, RequestVolumeByType

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])


@router.get("/stats", response_model=DashboardStats)
def get_stats(db: Session = Depends(get_db)) -> DashboardStats:
    total = db.query(func.count(LegalRequest.id)).scalar() or 0

    status_counts = (
        db.query(LegalRequest.status, func.count(LegalRequest.id))
        .group_by(LegalRequest.status)
        .all()
    )
    by_status = {status.value: count for status, count in status_counts}

    queue_depth = by_status.get(RequestStatus.NEW.value, 0) + by_status.get(
        RequestStatus.IN_PROGRESS.value, 0
    )

    return DashboardStats(
        total_requests=total,
        by_status=by_status,
        queue_depth=queue_depth,
    )


@router.get("/volume-by-type", response_model=list[RequestVolumeByType])
def get_volume_by_type(
    db: Session = Depends(get_db),
) -> list[RequestVolumeByType]:
    results = (
        db.query(LegalRequest.request_type, func.count(LegalRequest.id))
        .filter(LegalRequest.request_type.isnot(None))
        .group_by(LegalRequest.request_type)
        .order_by(func.count(LegalRequest.id).desc())
        .all()
    )
    return [
        RequestVolumeByType(request_type=rt, count=count) for rt, count in results
    ]


@router.get("/cycle-times", response_model=list[CycleTimeStats])
def get_cycle_times(
    db: Session = Depends(get_db),
) -> list[CycleTimeStats]:
    # Only consider resolved requests with both timestamps
    resolved = (
        db.query(LegalRequest)
        .filter(
            LegalRequest.status == RequestStatus.RESOLVED,
            LegalRequest.resolved_at.isnot(None),
            LegalRequest.request_type.isnot(None),
        )
        .all()
    )

    # Group by request type and compute average cycle time
    cycle_data: dict[str, list[float]] = {}
    for req in resolved:
        hours = (req.resolved_at - req.created_at).total_seconds() / 3600
        cycle_data.setdefault(req.request_type, []).append(hours)

    return [
        CycleTimeStats(
            request_type=rt,
            avg_hours=round(sum(hours) / len(hours), 1),
            count=len(hours),
        )
        for rt, hours in sorted(cycle_data.items())
    ]
