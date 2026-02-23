import enum
from datetime import datetime, timezone

from sqlalchemy import (
    Boolean,
    DateTime,
    Enum,
    ForeignKey,
    Integer,
    JSON,
    String,
    Text,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class RequestStatus(str, enum.Enum):
    NEW = "new"
    IN_PROGRESS = "in_progress"
    RESOLVED = "resolved"
    CANCELLED = "cancelled"


class UrgencyLevel(str, enum.Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class RequestType(Base):
    __tablename__ = "request_types"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    description: Mapped[str] = mapped_column(Text, default="")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow
    )

    routing_rules: Mapped[list["RoutingRule"]] = relationship(
        back_populates="request_type"
    )


class TeamMember(Base):
    __tablename__ = "team_members"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    email: Mapped[str] = mapped_column(String(254), unique=True, nullable=False)
    specialties: Mapped[list] = mapped_column(JSON, default=list)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow
    )

    routing_rules: Mapped[list["RoutingRule"]] = relationship(
        back_populates="team_member"
    )
    assigned_requests: Mapped[list["LegalRequest"]] = relationship(
        back_populates="assigned_member"
    )


class RoutingRule(Base):
    __tablename__ = "routing_rules"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    request_type_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("request_types.id"), nullable=False
    )
    team_member_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("team_members.id"), nullable=False
    )
    priority: Mapped[int] = mapped_column(Integer, default=0)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    request_type: Mapped["RequestType"] = relationship(back_populates="routing_rules")
    team_member: Mapped["TeamMember"] = relationship(back_populates="routing_rules")


class LegalRequest(Base):
    __tablename__ = "legal_requests"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)

    # Requester info
    requester_name: Mapped[str] = mapped_column(String(200), nullable=False)
    requester_email: Mapped[str] = mapped_column(String(254), nullable=False)
    requester_department: Mapped[str] = mapped_column(String(100), default="")

    # AI triage results
    request_type: Mapped[str | None] = mapped_column(String(100), nullable=True)
    urgency: Mapped[str | None] = mapped_column(
        Enum(UrgencyLevel), nullable=True
    )
    urgency_reasoning: Mapped[str] = mapped_column(Text, default="")
    extracted_details: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    classification_method: Mapped[str] = mapped_column(
        String(20), default="pending"
    )  # "ai", "fallback", "pending"

    # Status and assignment
    status: Mapped[RequestStatus] = mapped_column(
        Enum(RequestStatus), default=RequestStatus.NEW
    )
    assigned_to: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("team_members.id"), nullable=True
    )

    # Timestamps (all UTC)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow
    )
    resolved_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    # Relationships
    assigned_member: Mapped[TeamMember | None] = relationship(
        back_populates="assigned_requests"
    )
