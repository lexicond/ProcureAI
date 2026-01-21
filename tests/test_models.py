"""
Tests for data models.
"""

import pytest
from datetime import datetime
from src.models.tender import Tender, NoticeType, AICategory, ClassificationResult
from src.models.alert import Alert, AlertType, AlertSeverity, DuplicationAnalysis


def test_tender_creation():
    """Test creating a Tender object."""
    tender = Tender(
        procurement_notice_id="TEST-001",
        title="Test Tender",
        description="Test description",
        notice_type=NoticeType.CONTRACT_NOTICE,
        buyer_organization="Test Org",
        value_high=1000000,
        currency="GBP",
        publication_date=datetime.now(),
        cpv_codes=["72000000"],
        data_source="Test"
    )

    assert tender.procurement_notice_id == "TEST-001"
    assert tender.title == "Test Tender"
    assert tender.buyer_organization == "Test Org"
    assert tender.value_high == 1000000


def test_tender_is_ai_related():
    """Test is_ai_related method."""
    tender = Tender(
        procurement_notice_id="TEST-001",
        title="Test",
        description="Test",
        notice_type=NoticeType.CONTRACT_NOTICE,
        buyer_organization="Test",
        publication_date=datetime.now(),
        cpv_codes=[],
        data_source="Test"
    )

    # Initially not AI-related
    assert tender.is_ai_related() is False

    # Add classification
    tender.ai_classification = ClassificationResult(
        is_ai_related=True,
        category=AICategory.COMPUTE_INFRASTRUCTURE,
        confidence=0.9,
        reasoning="Test"
    )

    assert tender.is_ai_related() is True


def test_tender_get_estimated_value():
    """Test get_estimated_value method."""
    tender1 = Tender(
        procurement_notice_id="TEST-001",
        title="Test",
        description="Test",
        notice_type=NoticeType.CONTRACT_NOTICE,
        buyer_organization="Test",
        value_high=1000000,
        publication_date=datetime.now(),
        cpv_codes=[],
        data_source="Test"
    )

    assert tender1.get_estimated_value() == 1000000

    tender2 = Tender(
        procurement_notice_id="TEST-002",
        title="Test",
        description="Test",
        notice_type=NoticeType.AWARD_NOTICE,
        buyer_organization="Test",
        award_value=500000,
        publication_date=datetime.now(),
        cpv_codes=[],
        data_source="Test"
    )

    assert tender2.get_estimated_value() == 500000


def test_classification_result():
    """Test ClassificationResult model."""
    classification = ClassificationResult(
        is_ai_related=True,
        category=AICategory.ADOPTION_DEPLOYMENT,
        confidence=0.95,
        reasoning="Strong AI indicators",
        secondary_categories=[AICategory.DATA_MANAGEMENT]
    )

    assert classification.is_ai_related is True
    assert classification.category == AICategory.ADOPTION_DEPLOYMENT
    assert classification.confidence == 0.95
    assert len(classification.secondary_categories) == 1


def test_alert_creation():
    """Test creating an Alert object."""
    alert = Alert(
        alert_id="ALERT-001",
        alert_type=AlertType.DUPLICATION,
        severity=AlertSeverity.HIGH,
        subject="Test Alert",
        summary="Test summary",
        details="Test details",
        tender_ids=["TEST-001", "TEST-002"]
    )

    assert alert.alert_id == "ALERT-001"
    assert alert.alert_type == AlertType.DUPLICATION
    assert alert.severity == AlertSeverity.HIGH


def test_alert_priority_score():
    """Test alert priority scoring."""
    alert1 = Alert(
        alert_id="ALERT-001",
        alert_type=AlertType.DUPLICATION,
        severity=AlertSeverity.CRITICAL,
        subject="Critical",
        summary="Summary",
        details="Details",
        estimated_savings=2000000
    )

    alert2 = Alert(
        alert_id="ALERT-002",
        alert_type=AlertType.DUPLICATION,
        severity=AlertSeverity.MEDIUM,
        subject="Medium",
        summary="Summary",
        details="Details",
        estimated_savings=50000
    )

    assert alert1.get_priority_score() > alert2.get_priority_score()


def test_alert_email_subject():
    """Test email subject formatting."""
    alert = Alert(
        alert_id="ALERT-001",
        alert_type=AlertType.DUPLICATION,
        severity=AlertSeverity.CRITICAL,
        subject="Test Alert",
        summary="Summary",
        details="Details"
    )

    email_subject = alert.to_email_subject()
    assert "CRITICAL" in email_subject
    assert "Test Alert" in email_subject


def test_duplication_analysis():
    """Test DuplicationAnalysis model."""
    analysis = DuplicationAnalysis(
        is_duplicate=True,
        similarity_score=0.92,
        same_capability=True,
        can_consolidate=True,
        consolidation_barriers=["Timing mismatch"],
        potential_savings=500000.0,
        duplication_risk_score=88,
        reasoning="High similarity in requirements",
        recommendations=["Coordinate procurement", "Consider joint tender"]
    )

    assert analysis.is_duplicate is True
    assert analysis.similarity_score == 0.92
    assert analysis.duplication_risk_score == 88
    assert len(analysis.recommendations) == 2
