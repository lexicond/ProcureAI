"""
Data models for government procurement tenders.

Based on OCDS (Open Contracting Data Standard) and Tussell schema.
"""

from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field, validator
from enum import Enum


class NoticeType(str, Enum):
    """Types of procurement notices."""
    CONTRACT_NOTICE = "Contract Notice"
    AWARD_NOTICE = "Award Notice"
    CONTRACT_AMENDMENT = "Contract Amendment"
    PRIOR_INFORMATION_NOTICE = "Prior Information Notice"
    OTHER = "Other"


class AICategory(str, Enum):
    """AI Opportunities Action Plan categories."""
    COMPUTE_INFRASTRUCTURE = "Compute & Infrastructure"
    ADOPTION_DEPLOYMENT = "Adoption & Deployment"
    SKILLS_WORKFORCE = "Skills & Workforce"
    INNOVATION_FRONTIER = "Innovation & Frontier AI"
    GOVERNANCE_REGULATION = "Governance, Management & Regulation"
    DATA_MANAGEMENT = "Data Management & Enablement"
    MARKET_CONFIDENCE = "Market Confidence & Public Trust"
    NOT_AI_RELATED = "NOT AI-RELATED"


class ClassificationResult(BaseModel):
    """Result of AI classification."""
    is_ai_related: bool = Field(..., description="Whether tender is AI-related")
    category: AICategory = Field(..., description="Primary AI category")
    confidence: float = Field(..., ge=0.0, le=1.0, description="Confidence score")
    reasoning: str = Field(..., description="Explanation of classification")
    secondary_categories: List[AICategory] = Field(
        default_factory=list,
        description="Additional relevant categories"
    )


class Tender(BaseModel):
    """
    Government procurement tender record.

    Based on OCDS standard with extensions for UK government data.
    """
    # Core identifiers
    procurement_notice_id: str = Field(..., description="Unique procurement notice ID")
    data_source: str = Field(default="Find a Tender", description="Source of tender data")

    # Basic information
    title: str = Field(..., description="Tender title")
    description: str = Field(..., description="Full tender description")
    notice_type: NoticeType = Field(..., description="Type of procurement notice")

    # Buyer information
    buyer_organization: str = Field(..., description="Contracting authority name")
    buyer_category_level_1: Optional[str] = Field(None, description="Top-level category")
    buyer_category_level_2: Optional[str] = Field(None, description="Second-level category")
    buyer_address: Optional[str] = Field(None, description="Buyer address")
    buyer_town: Optional[str] = Field(None, description="Buyer town")
    buyer_county: Optional[str] = Field(None, description="Buyer county")
    buyer_postcode: Optional[str] = Field(None, description="Buyer postcode")
    buyer_region: Optional[str] = Field(None, description="Buyer region")

    # Financial information
    value_low: Optional[float] = Field(None, description="Estimated value (low)")
    value_high: Optional[float] = Field(None, description="Estimated value (high)")
    currency: str = Field(default="GBP", description="Currency code")
    award_value: Optional[float] = Field(None, description="Actual award value")

    # Dates
    publication_date: datetime = Field(..., description="Publication date")
    submission_deadline: Optional[datetime] = Field(None, description="Submission deadline")
    contract_start_date: Optional[datetime] = Field(None, description="Contract start date")
    contract_end_date: Optional[datetime] = Field(None, description="Contract end date")
    date_awarded: Optional[datetime] = Field(None, description="Award date")

    # Contract details
    contract_duration_months: Optional[int] = Field(
        None,
        description="Contract duration in months"
    )
    contract_type: Optional[str] = Field(None, description="Type of contract")

    # CPV (Common Procurement Vocabulary) codes
    cpv_codes: List[str] = Field(default_factory=list, description="CPV codes")
    cpv_descriptions: List[str] = Field(default_factory=list, description="CPV descriptions")
    cpv_sector_level_1: Optional[str] = Field(None, description="CPV sector level 1")
    cpv_sector_level_2: Optional[str] = Field(None, description="CPV sector level 2")
    cpv_sector_level_3: Optional[str] = Field(None, description="CPV sector level 3")

    # Supplier information (for award notices)
    awarded_supplier: Optional[str] = Field(None, description="Awarded supplier name")
    supplier_group_name: Optional[str] = Field(None, description="Supplier parent company")
    supplier_company_number: Optional[str] = Field(None, description="Company registration number")
    supplier_sme: Optional[bool] = Field(None, description="Is supplier an SME")
    supplier_address: Optional[str] = Field(None, description="Supplier address")
    supplier_town: Optional[str] = Field(None, description="Supplier town")
    supplier_postcode: Optional[str] = Field(None, description="Supplier postcode")
    supplier_region: Optional[str] = Field(None, description="Supplier region")
    supplier_country: Optional[str] = Field(None, description="Supplier country")

    # Contract characteristics
    suitable_for_sme: Optional[bool] = Field(None, description="Suitable for SMEs")
    suitable_for_vco: Optional[bool] = Field(None, description="Suitable for VCOs")
    framework_agreement: Optional[bool] = Field(None, description="Is framework agreement")
    call_off_contract: Optional[bool] = Field(None, description="Is call-off contract")
    awarded_under_framework: Optional[str] = Field(None, description="Framework used")
    joint_procurement: Optional[bool] = Field(None, description="Is joint procurement")
    contract_can_renew: Optional[bool] = Field(None, description="Contract renewable")
    subcontract_possible: Optional[bool] = Field(None, description="Subcontracting allowed")

    # Location
    location: Optional[str] = Field(None, description="Contract location")

    # AI classification (populated by filter component)
    ai_classification: Optional[ClassificationResult] = Field(
        None,
        description="AI classification result"
    )

    # Metadata
    url: Optional[str] = Field(None, description="URL to tender notice")
    created_at: datetime = Field(default_factory=datetime.now, description="Record creation time")
    updated_at: datetime = Field(default_factory=datetime.now, description="Record update time")

    # Additional raw data
    raw_data: Dict[str, Any] = Field(
        default_factory=dict,
        description="Original raw data from source"
    )

    class Config:
        """Pydantic config."""
        json_encoders = {
            datetime: lambda v: v.isoformat(),
        }
        use_enum_values = True

    @validator("publication_date", "submission_deadline", "contract_start_date",
               "contract_end_date", "date_awarded", pre=True)
    def parse_datetime(cls, v):
        """Parse datetime strings."""
        if v is None:
            return v
        if isinstance(v, datetime):
            return v
        if isinstance(v, str):
            # Try various datetime formats
            for fmt in [
                "%Y-%m-%dT%H:%M:%S.%fZ",
                "%Y-%m-%dT%H:%M:%SZ",
                "%Y-%m-%dT%H:%M:%S",
                "%Y-%m-%d",
            ]:
                try:
                    return datetime.strptime(v, fmt)
                except ValueError:
                    continue
            # If no format works, try isoformat
            try:
                return datetime.fromisoformat(v.replace("Z", "+00:00"))
            except ValueError:
                pass
        return v

    def is_ai_related(self) -> bool:
        """Check if tender is classified as AI-related."""
        if self.ai_classification is None:
            return False
        return self.ai_classification.is_ai_related

    def get_ai_category(self) -> Optional[AICategory]:
        """Get primary AI category."""
        if self.ai_classification is None:
            return None
        return self.ai_classification.category

    def get_estimated_value(self) -> Optional[float]:
        """Get estimated value (prefer high, fallback to low)."""
        return self.value_high or self.value_low or self.award_value

    def to_summary_dict(self) -> Dict[str, Any]:
        """Create a summary dictionary for display."""
        return {
            "id": self.procurement_notice_id,
            "title": self.title,
            "buyer": self.buyer_organization,
            "value": self.get_estimated_value(),
            "publication_date": self.publication_date.isoformat(),
            "ai_category": self.get_ai_category().value if self.get_ai_category() else None,
            "supplier": self.awarded_supplier,
        }
