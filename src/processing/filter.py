"""
Component 1: Filter - Identify AI-related tenders.

Filters and classifies government tenders for AI relevance using a combination
of keyword matching and semantic analysis via Claude.
"""

import logging
from typing import List, Dict, Any, Optional
import re

from src.models.tender import Tender, ClassificationResult, AICategory
from src.utils.llm import get_claude_client
from src.config import AI_CATEGORIES

logger = logging.getLogger(__name__)


# AI-related keywords for fast pre-filtering
AI_KEYWORDS = {
    'primary': [
        'artificial intelligence', 'machine learning', 'deep learning',
        'neural network', 'ai', 'ml', 'llm', 'large language model',
        'natural language processing', 'nlp', 'computer vision',
        'generative ai', 'gen ai', 'chatbot', 'ai assistant',
    ],
    'secondary': [
        'predictive analytics', 'data science', 'algorithm', 'model training',
        'inference', 'classification', 'clustering', 'recommendation engine',
        'sentiment analysis', 'image recognition', 'speech recognition',
        'automation', 'intelligent system', 'cognitive', 'autonomous',
    ],
    'infrastructure': [
        'gpu', 'tpu', 'nvidia', 'cuda', 'azure ai', 'aws sagemaker',
        'google cloud ai', 'databricks', 'mlops', 'ml platform',
    ]
}


class TenderFilter:
    """
    Filters and classifies government tenders for AI relevance.
    """

    def __init__(self):
        """Initialize the tender filter."""
        self.claude = get_claude_client()
        self.logger = logging.getLogger(__name__)

    def keyword_filter(self, tender: Tender) -> bool:
        """
        Fast keyword-based pre-filter to identify potentially AI-related tenders.

        Args:
            tender: Tender to check

        Returns:
            True if tender matches AI keywords
        """
        # Combine searchable text
        text = f"{tender.title} {tender.description}".lower()

        # Check for CPV codes related to IT services
        it_cpv_codes = ['72000000', '48000000', '72200000', '72400000']
        has_it_cpv = any(
            cpv.startswith(tuple(it_cpv_codes))
            for cpv in tender.cpv_codes
        )

        # Check primary keywords (strong signals)
        for keyword in AI_KEYWORDS['primary']:
            # Use word boundaries to avoid false matches
            pattern = r'\b' + re.escape(keyword) + r'\b'
            if re.search(pattern, text, re.IGNORECASE):
                self.logger.debug(f"Matched primary keyword: {keyword}")
                return True

        # Check secondary keywords (weaker signals, need IT CPV too)
        if has_it_cpv:
            for keyword in AI_KEYWORDS['secondary']:
                pattern = r'\b' + re.escape(keyword) + r'\b'
                if re.search(pattern, text, re.IGNORECASE):
                    self.logger.debug(f"Matched secondary keyword: {keyword}")
                    return True

        # Check infrastructure keywords
        for keyword in AI_KEYWORDS['infrastructure']:
            pattern = r'\b' + re.escape(keyword) + r'\b'
            if re.search(pattern, text, re.IGNORECASE):
                self.logger.debug(f"Matched infrastructure keyword: {keyword}")
                return True

        return False

    def classify_tender(self, tender: Tender) -> ClassificationResult:
        """
        Classify a tender as AI-related or not using Claude.

        Args:
            tender: Tender to classify

        Returns:
            Classification result
        """
        try:
            # First apply keyword filter for efficiency
            if not self.keyword_filter(tender):
                # If no keywords match, it's likely not AI-related
                return ClassificationResult(
                    is_ai_related=False,
                    category=AICategory.NOT_AI_RELATED,
                    confidence=0.9,
                    reasoning="No AI-related keywords found in title or description",
                    secondary_categories=[]
                )

            # Use Claude for semantic classification
            result = self.claude.classify_tender(
                title=tender.title,
                description=tender.description,
                cpv_codes=tender.cpv_codes,
                categories=AI_CATEGORIES
            )

            # Convert to ClassificationResult
            classification = ClassificationResult(
                is_ai_related=result['is_ai_related'],
                category=AICategory(result['category']),
                confidence=result['confidence'],
                reasoning=result['reasoning'],
                secondary_categories=[
                    AICategory(cat) for cat in result.get('secondary_categories', [])
                ]
            )

            self.logger.info(
                f"Classified tender {tender.procurement_notice_id}: "
                f"AI={classification.is_ai_related}, "
                f"Category={classification.category.value}, "
                f"Confidence={classification.confidence:.2f}"
            )

            return classification

        except Exception as e:
            self.logger.error(f"Failed to classify tender: {e}")
            # Return a default classification on error
            return ClassificationResult(
                is_ai_related=False,
                category=AICategory.NOT_AI_RELATED,
                confidence=0.0,
                reasoning=f"Classification failed: {str(e)}",
                secondary_categories=[]
            )

    def classify_tender_fast(self, tender: Tender) -> ClassificationResult:
        """
        Fast classification using only keyword matching (no LLM).

        Useful for quick filtering when LLM calls are too expensive or slow.

        Args:
            tender: Tender to classify

        Returns:
            Classification result
        """
        is_ai_related = self.keyword_filter(tender)

        if not is_ai_related:
            return ClassificationResult(
                is_ai_related=False,
                category=AICategory.NOT_AI_RELATED,
                confidence=0.8,
                reasoning="No AI-related keywords detected",
                secondary_categories=[]
            )

        # Try to infer category from keywords
        text = f"{tender.title} {tender.description}".lower()

        category = AICategory.ADOPTION_DEPLOYMENT  # Default
        if any(kw in text for kw in ['gpu', 'cloud', 'compute', 'infrastructure']):
            category = AICategory.COMPUTE_INFRASTRUCTURE
        elif any(kw in text for kw in ['train', 'skill', 'education', 'capability']):
            category = AICategory.SKILLS_WORKFORCE
        elif any(kw in text for kw in ['research', 'innovation', 'frontier']):
            category = AICategory.INNOVATION_FRONTIER
        elif any(kw in text for kw in ['governance', 'regulation', 'compliance', 'ethics']):
            category = AICategory.GOVERNANCE_REGULATION
        elif any(kw in text for kw in ['data', 'dataset', 'storage']):
            category = AICategory.DATA_MANAGEMENT

        return ClassificationResult(
            is_ai_related=True,
            category=category,
            confidence=0.6,  # Lower confidence for keyword-only
            reasoning="Keyword-based classification (fast mode)",
            secondary_categories=[]
        )

    def filter_and_classify(
        self,
        tenders: List[Tender],
        use_fast_mode: bool = False
    ) -> List[Tender]:
        """
        Filter and classify a list of tenders.

        Args:
            tenders: List of tenders to process
            use_fast_mode: Use fast keyword-only classification

        Returns:
            List of tenders with AI classifications added
        """
        self.logger.info(f"Filtering and classifying {len(tenders)} tenders")

        classified_tenders = []

        for tender in tenders:
            if use_fast_mode:
                classification = self.classify_tender_fast(tender)
            else:
                classification = self.classify_tender(tender)

            # Add classification to tender
            tender.ai_classification = classification

            # Only keep AI-related tenders
            if classification.is_ai_related:
                classified_tenders.append(tender)

        self.logger.info(
            f"Filtered to {len(classified_tenders)} AI-related tenders "
            f"from {len(tenders)} total"
        )

        return classified_tenders

    def get_category_counts(self, tenders: List[Tender]) -> Dict[str, int]:
        """
        Get counts of tenders by AI category.

        Args:
            tenders: List of classified tenders

        Returns:
            Dictionary of category counts
        """
        counts = {}
        for tender in tenders:
            if tender.ai_classification:
                category = tender.ai_classification.category.value
                counts[category] = counts.get(category, 0) + 1

        return counts

    def get_high_confidence_tenders(
        self,
        tenders: List[Tender],
        min_confidence: float = 0.8
    ) -> List[Tender]:
        """
        Filter tenders by confidence threshold.

        Args:
            tenders: List of classified tenders
            min_confidence: Minimum confidence score

        Returns:
            List of high-confidence tenders
        """
        return [
            tender for tender in tenders
            if tender.ai_classification
            and tender.ai_classification.confidence >= min_confidence
        ]
