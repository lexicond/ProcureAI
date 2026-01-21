"""
Data models for procurement alerts and notifications.
"""

from datetime import datetime
from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field
from enum import Enum

from src.models.tender import Tender


class AlertSeverity(str, Enum):
    """Alert severity levels."""
    CRITICAL = "CRITICAL"
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"


class AlertType(str, Enum):
    """Types of alerts."""
    DUPLICATION = "DUPLICATION"
    QUALITY_CONCERN = "QUALITY_CONCERN"
    CONSOLIDATION_OPPORTUNITY = "CONSOLIDATION_OPPORTUNITY"
    WEEKLY_BRIEFING = "WEEKLY_BRIEFING"
    ANOMALY = "ANOMALY"


class AlertStatus(str, Enum):
    """Alert processing status."""
    PENDING = "PENDING"
    SENT = "SENT"
    FAILED = "FAILED"
    DISMISSED = "DISMISSED"


class DuplicationAnalysis(BaseModel):
    """Detailed duplication analysis."""
    is_duplicate: bool = Field(..., description="Whether tenders are duplicates")
    similarity_score: float = Field(..., ge=0.0, le=1.0, description="Similarity score")
    same_capability: bool = Field(..., description="Are they procuring same capability")
    can_consolidate: bool = Field(..., description="Can these be consolidated")
    consolidation_barriers: List[str] = Field(
        default_factory=list,
        description="Barriers to consolidation"
    )
    potential_savings: Optional[float] = Field(
        None,
        description="Estimated savings from consolidation"
    )
    duplication_risk_score: int = Field(
        ...,
        ge=0,
        le=100,
        description="Overall duplication risk (0-100)"
    )
    reasoning: str = Field(..., description="Detailed explanation")
    recommendations: List[str] = Field(
        default_factory=list,
        description="Actionable recommendations"
    )


class Alert(BaseModel):
    """
    Procurement intelligence alert.
    """
    # Core fields
    alert_id: str = Field(..., description="Unique alert identifier")
    alert_type: AlertType = Field(..., description="Type of alert")
    severity: AlertSeverity = Field(..., description="Alert severity")
    status: AlertStatus = Field(
        default=AlertStatus.PENDING,
        description="Processing status"
    )

    # Content
    subject: str = Field(..., description="Alert subject line")
    summary: str = Field(..., description="Brief summary")
    details: str = Field(..., description="Detailed analysis")
    recommendations: List[str] = Field(
        default_factory=list,
        description="Actionable recommendations"
    )

    # Related tenders
    tenders: List[Tender] = Field(default_factory=list, description="Related tenders")
    tender_ids: List[str] = Field(default_factory=list, description="Related tender IDs")

    # Duplication-specific fields
    duplication_analysis: Optional[DuplicationAnalysis] = Field(
        None,
        description="Duplication analysis details"
    )

    # Impact metrics
    estimated_savings: Optional[float] = Field(
        None,
        description="Estimated financial savings"
    )
    affected_departments: List[str] = Field(
        default_factory=list,
        description="Affected government departments"
    )

    # Routing
    recipients: List[str] = Field(default_factory=list, description="Alert recipients")
    approved_for_external: bool = Field(
        default=False,
        description="Approved for external distribution"
    )

    # Links
    dashboard_link: Optional[str] = Field(None, description="Link to dashboard")

    # Timestamps
    created_at: datetime = Field(
        default_factory=datetime.now,
        description="Alert creation time"
    )
    sent_at: Optional[datetime] = Field(None, description="Alert sent time")

    # Additional data
    metadata: Dict[str, Any] = Field(
        default_factory=dict,
        description="Additional metadata"
    )

    class Config:
        """Pydantic config."""
        json_encoders = {
            datetime: lambda v: v.isoformat(),
        }
        use_enum_values = True

    def get_priority_score(self) -> int:
        """Calculate priority score for sorting."""
        severity_scores = {
            AlertSeverity.CRITICAL: 100,
            AlertSeverity.HIGH: 75,
            AlertSeverity.MEDIUM: 50,
            AlertSeverity.LOW: 25,
        }
        base_score = severity_scores.get(self.severity, 0)

        # Boost score for high savings potential
        if self.estimated_savings:
            if self.estimated_savings > 1000000:  # £1M+
                base_score += 20
            elif self.estimated_savings > 100000:  # £100K+
                base_score += 10

        return base_score

    def to_email_subject(self) -> str:
        """Generate email subject line."""
        severity_prefix = {
            AlertSeverity.CRITICAL: "🚨 CRITICAL",
            AlertSeverity.HIGH: "⚠️ HIGH PRIORITY",
            AlertSeverity.MEDIUM: "📊 MEDIUM PRIORITY",
            AlertSeverity.LOW: "ℹ️ INFO",
        }
        prefix = severity_prefix.get(self.severity, "")
        return f"{prefix}: {self.subject}"


class WeeklyBriefing(BaseModel):
    """Weekly intelligence briefing."""
    briefing_id: str = Field(..., description="Unique briefing ID")
    week_start: datetime = Field(..., description="Week start date")
    week_end: datetime = Field(..., description="Week end date")

    # Summary statistics
    total_tenders: int = Field(..., description="Total tenders published")
    ai_tenders: int = Field(..., description="AI-related tenders")
    total_value: float = Field(..., description="Total estimated value")
    duplications_detected: int = Field(..., description="Number of duplications")

    # Top trends
    top_categories: List[Dict[str, Any]] = Field(
        default_factory=list,
        description="Top AI categories"
    )
    top_departments: List[Dict[str, Any]] = Field(
        default_factory=list,
        description="Most active departments"
    )
    top_suppliers: List[Dict[str, Any]] = Field(
        default_factory=list,
        description="Top suppliers"
    )

    # Alerts
    critical_alerts: List[Alert] = Field(
        default_factory=list,
        description="Critical alerts this week"
    )
    high_alerts: List[Alert] = Field(
        default_factory=list,
        description="High priority alerts"
    )

    # Narrative
    executive_summary: str = Field(..., description="Executive summary")
    key_insights: List[str] = Field(default_factory=list, description="Key insights")
    recommended_actions: List[str] = Field(
        default_factory=list,
        description="Recommended actions"
    )

    # Metadata
    created_at: datetime = Field(
        default_factory=datetime.now,
        description="Briefing creation time"
    )

    class Config:
        """Pydantic config."""
        json_encoders = {
            datetime: lambda v: v.isoformat(),
        }
