"""
Basic tests for the Filter component.
"""

import pytest
from datetime import datetime
from src.models.tender import Tender, NoticeType, AICategory
from src.processing.filter import TenderFilter


@pytest.fixture
def sample_ai_tender():
    """Create a sample AI-related tender."""
    return Tender(
        procurement_notice_id="TEST-001",
        title="Machine Learning Platform",
        description="Provision of ML platform for model training and deployment",
        notice_type=NoticeType.CONTRACT_NOTICE,
        buyer_organization="Test Department",
        value_high=1000000,
        currency="GBP",
        publication_date=datetime.now(),
        cpv_codes=["72000000"],
        data_source="Test"
    )


@pytest.fixture
def sample_non_ai_tender():
    """Create a sample non-AI tender."""
    return Tender(
        procurement_notice_id="TEST-002",
        title="Office Furniture",
        description="Supply of office desks and chairs",
        notice_type=NoticeType.CONTRACT_NOTICE,
        buyer_organization="Test Department",
        value_high=50000,
        currency="GBP",
        publication_date=datetime.now(),
        cpv_codes=["39100000"],
        data_source="Test"
    )


def test_keyword_filter_ai_tender(sample_ai_tender):
    """Test keyword filter identifies AI tender."""
    filter_component = TenderFilter()
    result = filter_component.keyword_filter(sample_ai_tender)
    assert result is True


def test_keyword_filter_non_ai_tender(sample_non_ai_tender):
    """Test keyword filter rejects non-AI tender."""
    filter_component = TenderFilter()
    result = filter_component.keyword_filter(sample_non_ai_tender)
    assert result is False


def test_fast_classification_ai_tender(sample_ai_tender):
    """Test fast classification on AI tender."""
    filter_component = TenderFilter()
    classification = filter_component.classify_tender_fast(sample_ai_tender)

    assert classification.is_ai_related is True
    assert classification.category in [cat for cat in AICategory]
    assert 0.0 <= classification.confidence <= 1.0


def test_fast_classification_non_ai_tender(sample_non_ai_tender):
    """Test fast classification on non-AI tender."""
    filter_component = TenderFilter()
    classification = filter_component.classify_tender_fast(sample_non_ai_tender)

    assert classification.is_ai_related is False
    assert classification.category == AICategory.NOT_AI_RELATED


def test_filter_and_classify_batch():
    """Test batch filtering and classification."""
    tenders = [
        Tender(
            procurement_notice_id=f"TEST-{i}",
            title="AI Chatbot" if i % 2 == 0 else "Office Supplies",
            description="AI assistant" if i % 2 == 0 else "Supplies for office",
            notice_type=NoticeType.CONTRACT_NOTICE,
            buyer_organization="Test Dept",
            value_high=100000,
            currency="GBP",
            publication_date=datetime.now(),
            cpv_codes=["72000000"],
            data_source="Test"
        )
        for i in range(10)
    ]

    filter_component = TenderFilter()
    ai_tenders = filter_component.filter_and_classify(tenders, use_fast_mode=True)

    # Should identify roughly half as AI (those with "AI Chatbot" title)
    assert len(ai_tenders) >= 4
    assert all(t.ai_classification is not None for t in ai_tenders)
    assert all(t.ai_classification.is_ai_related for t in ai_tenders)


def test_get_category_counts():
    """Test category counting."""
    # Create tenders with classifications
    tenders = []
    for i in range(5):
        tender = Tender(
            procurement_notice_id=f"TEST-{i}",
            title="AI Project",
            description="AI description",
            notice_type=NoticeType.CONTRACT_NOTICE,
            buyer_organization="Test Dept",
            value_high=100000,
            currency="GBP",
            publication_date=datetime.now(),
            cpv_codes=["72000000"],
            data_source="Test"
        )
        tenders.append(tender)

    filter_component = TenderFilter()
    ai_tenders = filter_component.filter_and_classify(tenders, use_fast_mode=True)

    counts = filter_component.get_category_counts(ai_tenders)

    assert isinstance(counts, dict)
    assert sum(counts.values()) == len(ai_tenders)


def test_high_confidence_filter():
    """Test filtering by confidence threshold."""
    tenders = [
        Tender(
            procurement_notice_id="TEST-1",
            title="Machine Learning Platform",
            description="ML operations platform",
            notice_type=NoticeType.CONTRACT_NOTICE,
            buyer_organization="Test Dept",
            value_high=100000,
            currency="GBP",
            publication_date=datetime.now(),
            cpv_codes=["72000000"],
            data_source="Test"
        )
    ]

    filter_component = TenderFilter()
    ai_tenders = filter_component.filter_and_classify(tenders, use_fast_mode=True)

    high_conf = filter_component.get_high_confidence_tenders(ai_tenders, min_confidence=0.5)

    assert len(high_conf) <= len(ai_tenders)
    assert all(t.ai_classification.confidence >= 0.5 for t in high_conf)
