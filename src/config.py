"""
Configuration management for Procure system.

Handles loading environment variables and providing typed configuration
settings throughout the application.
"""

from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field, validator


class Settings(BaseSettings):
    """
    Application settings loaded from environment variables.
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore"
    )

    # Anthropic Claude API
    anthropic_api_key: str = Field(..., description="Anthropic API key")

    # Find a Tender API (OCDS)
    ocds_api_base_url: str = Field(
        default="https://www.find-tender.service.gov.uk/api",
        description="Base URL for OCDS API"
    )
    ocds_api_key: str = Field(default="", description="OCDS API key if required")

    # Database Configuration
    database_url: str = Field(
        default="postgresql://postgres:password@localhost:5432/procure",
        description="Database connection URL"
    )
    db_host: str = Field(default="localhost", description="Database host")
    db_port: int = Field(default=5432, description="Database port")
    db_name: str = Field(default="procure", description="Database name")
    db_user: str = Field(default="postgres", description="Database user")
    db_password: str = Field(default="password", description="Database password")

    # Slack Configuration
    slack_bot_token: str = Field(default="", description="Slack bot token")
    slack_channel_alerts: str = Field(
        default="#procure-alerts",
        description="Slack channel for alerts"
    )
    slack_channel_briefings: str = Field(
        default="#procure-briefings",
        description="Slack channel for briefings"
    )

    # Email Configuration
    email_smtp_host: str = Field(default="smtp.gmail.com", description="SMTP host")
    email_smtp_port: int = Field(default=587, description="SMTP port")
    email_from: str = Field(
        default="procure@i.ai.gov.uk",
        description="Email sender address"
    )
    email_password: str = Field(default="", description="Email password")

    # Alert Configuration
    alert_recipients_internal: str = Field(
        default="scan-team@i.ai.gov.uk",
        description="Comma-separated list of internal alert recipients"
    )
    duplication_threshold_critical: float = Field(
        default=0.95,
        ge=0.0,
        le=1.0,
        description="Similarity threshold for critical duplication alerts"
    )
    duplication_threshold_high: float = Field(
        default=0.85,
        ge=0.0,
        le=1.0,
        description="Similarity threshold for high duplication alerts"
    )
    duplication_threshold_medium: float = Field(
        default=0.70,
        ge=0.0,
        le=1.0,
        description="Similarity threshold for medium duplication alerts"
    )

    # LLM Configuration
    llm_model_classification: str = Field(
        default="claude-3-haiku-20240307",
        description="Model for tender classification"
    )
    llm_model_analysis: str = Field(
        default="claude-3-5-sonnet-20241022",
        description="Model for detailed analysis"
    )
    llm_max_tokens: int = Field(default=4096, description="Max tokens for LLM responses")
    llm_temperature: float = Field(
        default=0.0,
        ge=0.0,
        le=1.0,
        description="Temperature for LLM responses"
    )

    # System Configuration
    log_level: str = Field(default="INFO", description="Logging level")
    environment: str = Field(default="development", description="Environment name")
    debug: bool = Field(default=True, description="Debug mode")

    # Workflow Configuration
    ingestion_schedule_hours: int = Field(
        default=24,
        description="Hours between ingestion runs"
    )
    briefing_schedule_day: str = Field(
        default="monday",
        description="Day of week for briefings"
    )
    briefing_schedule_hour: int = Field(
        default=9,
        ge=0,
        le=23,
        description="Hour of day for briefings"
    )

    # Feature Flags
    enable_external_alerts: bool = Field(
        default=False,
        description="Enable alerts to external departments"
    )
    enable_quality_assessment: bool = Field(
        default=False,
        description="Enable quality assessment component"
    )
    enable_department_outreach: bool = Field(
        default=False,
        description="Enable direct department outreach"
    )

    @validator("alert_recipients_internal")
    def parse_recipients(cls, v: str) -> List[str]:
        """Parse comma-separated email addresses."""
        if isinstance(v, str):
            return [email.strip() for email in v.split(",") if email.strip()]
        return v

    def get_internal_recipients(self) -> List[str]:
        """Get list of internal alert recipients."""
        if isinstance(self.alert_recipients_internal, str):
            return [
                email.strip()
                for email in self.alert_recipients_internal.split(",")
                if email.strip()
            ]
        return self.alert_recipients_internal


# Global settings instance
settings = Settings()


# AI Category Constants
AI_CATEGORIES = [
    "Compute & Infrastructure",
    "Adoption & Deployment",
    "Skills & Workforce",
    "Innovation & Frontier AI",
    "Governance, Management & Regulation",
    "Data Management & Enablement",
    "Market Confidence & Public Trust",
    "NOT AI-RELATED",
]

# Alert Severity Levels
SEVERITY_CRITICAL = "CRITICAL"
SEVERITY_HIGH = "HIGH"
SEVERITY_MEDIUM = "MEDIUM"
SEVERITY_LOW = "LOW"

# Alert Types
ALERT_TYPE_DUPLICATION = "DUPLICATION"
ALERT_TYPE_QUALITY_CONCERN = "QUALITY_CONCERN"
ALERT_TYPE_CONSOLIDATION_OPPORTUNITY = "CONSOLIDATION_OPPORTUNITY"
ALERT_TYPE_WEEKLY_BRIEFING = "WEEKLY_BRIEFING"
