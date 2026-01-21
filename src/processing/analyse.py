"""
Component 2: Analyse - Detect duplication and overlap.

Identifies duplicated procurements across government using semantic similarity
and LLM-based analysis.
"""

import logging
from typing import List, Dict, Any, Tuple
import uuid

from src.models.tender import Tender
from src.models.alert import Alert, AlertType, AlertSeverity, DuplicationAnalysis
from src.utils.llm import get_claude_client
from src.utils.embeddings import generate_batch_embeddings
from src.utils.similarity import find_similar_pairs, calculate_tender_similarity
from src.config import settings

logger = logging.getLogger(__name__)


class DuplicationAnalyser:
    """
    Detects duplicated procurements across government.
    """

    def __init__(self):
        """Initialize the duplication analyser."""
        self.claude = get_claude_client()
        self.logger = logging.getLogger(__name__)

        # Thresholds from settings
        self.threshold_critical = settings.duplication_threshold_critical
        self.threshold_high = settings.duplication_threshold_high
        self.threshold_medium = settings.duplication_threshold_medium

    def _get_severity(self, similarity_score: float) -> AlertSeverity:
        """
        Determine alert severity based on similarity score.

        Args:
            similarity_score: Similarity score (0-1)

        Returns:
            Alert severity level
        """
        if similarity_score >= self.threshold_critical:
            return AlertSeverity.CRITICAL
        elif similarity_score >= self.threshold_high:
            return AlertSeverity.HIGH
        elif similarity_score >= self.threshold_medium:
            return AlertSeverity.MEDIUM
        else:
            return AlertSeverity.LOW

    def verify_duplication(
        self,
        tender_a: Tender,
        tender_b: Tender,
        similarity_score: float
    ) -> DuplicationAnalysis:
        """
        Use LLM to verify if two similar tenders are truly duplicative.

        Args:
            tender_a: First tender
            tender_b: Second tender
            similarity_score: Pre-calculated similarity score

        Returns:
            Duplication analysis
        """
        try:
            # Convert tenders to dict for LLM
            tender_a_dict = {
                'buyer_organization': tender_a.buyer_organization,
                'title': tender_a.title,
                'description': tender_a.description,
                'value_high': tender_a.value_high,
                'value_low': tender_a.value_low,
                'publication_date': tender_a.publication_date.isoformat(),
                'ai_category': (
                    tender_a.ai_classification.category.value
                    if tender_a.ai_classification
                    else 'Unknown'
                ),
            }

            tender_b_dict = {
                'buyer_organization': tender_b.buyer_organization,
                'title': tender_b.title,
                'description': tender_b.description,
                'value_high': tender_b.value_high,
                'value_low': tender_b.value_low,
                'publication_date': tender_b.publication_date.isoformat(),
                'ai_category': (
                    tender_b.ai_classification.category.value
                    if tender_b.ai_classification
                    else 'Unknown'
                ),
            }

            # Get analysis from Claude
            result = self.claude.analyze_duplication(
                tender_a_dict,
                tender_b_dict,
                similarity_score
            )

            # Convert to DuplicationAnalysis
            analysis = DuplicationAnalysis(
                is_duplicate=result['is_duplicate'],
                similarity_score=similarity_score,
                same_capability=result['same_capability'],
                can_consolidate=result['can_consolidate'],
                consolidation_barriers=result['consolidation_barriers'],
                potential_savings=result.get('potential_savings'),
                duplication_risk_score=result['duplication_risk_score'],
                reasoning=result['reasoning'],
                recommendations=result.get('recommendations', [])
            )

            self.logger.info(
                f"Duplication analysis: {tender_a.procurement_notice_id} vs "
                f"{tender_b.procurement_notice_id} - Risk: {analysis.duplication_risk_score}/100"
            )

            return analysis

        except Exception as e:
            self.logger.error(f"Failed to verify duplication: {e}")
            # Return a conservative analysis on error
            return DuplicationAnalysis(
                is_duplicate=False,
                similarity_score=similarity_score,
                same_capability=False,
                can_consolidate=False,
                consolidation_barriers=[f"Analysis failed: {str(e)}"],
                potential_savings=None,
                duplication_risk_score=0,
                reasoning="Duplication verification failed",
                recommendations=[]
            )

    def calculate_potential_savings(
        self,
        tender_a: Tender,
        tender_b: Tender
    ) -> float:
        """
        Estimate cost savings from consolidation.

        Simple heuristic: assume 15-20% savings from bulk purchasing and
        reduced overhead.

        Args:
            tender_a: First tender
            tender_b: Second tender

        Returns:
            Estimated savings in GBP
        """
        value_a = tender_a.get_estimated_value() or 0
        value_b = tender_b.get_estimated_value() or 0

        total_value = value_a + value_b

        # Assume 15-20% savings from consolidation
        savings_rate = 0.175  # 17.5% midpoint

        return total_value * savings_rate

    def detect_duplicates(
        self,
        tenders: List[Tender],
        threshold: float = None
    ) -> List[Alert]:
        """
        Identify potential duplications among tenders.

        Args:
            tenders: List of tenders to analyze
            threshold: Similarity threshold (uses medium threshold by default)

        Returns:
            List of duplication alerts
        """
        if threshold is None:
            threshold = self.threshold_medium

        self.logger.info(
            f"Detecting duplicates among {len(tenders)} tenders "
            f"(threshold={threshold})"
        )

        if len(tenders) < 2:
            self.logger.info("Not enough tenders to detect duplicates")
            return []

        # Generate embeddings for all tenders
        tender_dicts = []
        for tender in tenders:
            tender_dicts.append({
                'title': tender.title,
                'description': tender.description,
                'buyer_organization': tender.buyer_organization,
                'cpv_descriptions': tender.cpv_descriptions,
            })

        self.logger.info("Generating embeddings...")
        embeddings = generate_batch_embeddings(tender_dicts)

        # Find similar pairs
        self.logger.info("Finding similar pairs...")
        similar_pairs = find_similar_pairs(tender_dicts, embeddings, threshold)

        # Create alerts for similar pairs
        alerts = []
        for idx_a, idx_b, similarity in similar_pairs:
            tender_a = tenders[idx_a]
            tender_b = tenders[idx_b]

            # Verify duplication with LLM
            analysis = self.verify_duplication(tender_a, tender_b, similarity)

            # Only create alert if duplication is confirmed
            if analysis.is_duplicate or analysis.duplication_risk_score >= 60:
                alert = self._create_duplication_alert(
                    tender_a,
                    tender_b,
                    analysis
                )
                alerts.append(alert)

        self.logger.info(f"Created {len(alerts)} duplication alerts")

        # Sort by priority
        alerts.sort(key=lambda a: a.get_priority_score(), reverse=True)

        return alerts

    def _create_duplication_alert(
        self,
        tender_a: Tender,
        tender_b: Tender,
        analysis: DuplicationAnalysis
    ) -> Alert:
        """
        Create a duplication alert from analysis.

        Args:
            tender_a: First tender
            tender_b: Second tender
            analysis: Duplication analysis

        Returns:
            Alert object
        """
        # Determine severity
        severity = self._get_severity(analysis.similarity_score)

        # Generate summary
        summary = (
            f"{tender_a.buyer_organization} and {tender_b.buyer_organization} "
            f"are procuring similar AI capabilities. "
            f"Duplication risk: {analysis.duplication_risk_score}/100. "
        )

        if analysis.potential_savings:
            summary += f"Potential savings: £{analysis.potential_savings:,.0f}. "

        # Generate details
        details = f"""DUPLICATION ANALYSIS

TENDER A:
- Department: {tender_a.buyer_organization}
- Title: {tender_a.title}
- Value: £{tender_a.get_estimated_value() or 0:,.0f}
- Published: {tender_a.publication_date.strftime('%Y-%m-%d')}
- Notice ID: {tender_a.procurement_notice_id}

TENDER B:
- Department: {tender_b.buyer_organization}
- Title: {tender_b.title}
- Value: £{tender_b.get_estimated_value() or 0:,.0f}
- Published: {tender_b.publication_date.strftime('%Y-%m-%d')}
- Notice ID: {tender_b.procurement_notice_id}

ANALYSIS:
- Similarity Score: {analysis.similarity_score:.2%}
- Same Capability: {'Yes' if analysis.same_capability else 'No'}
- Can Consolidate: {'Yes' if analysis.can_consolidate else 'No'}
- Duplication Risk: {analysis.duplication_risk_score}/100

REASONING:
{analysis.reasoning}

CONSOLIDATION BARRIERS:
{chr(10).join('- ' + barrier for barrier in analysis.consolidation_barriers) if analysis.consolidation_barriers else 'None identified'}

POTENTIAL SAVINGS:
£{analysis.potential_savings:,.0f} (estimated) if analysis.potential_savings else 'Not calculated'
"""

        # Create alert
        alert = Alert(
            alert_id=str(uuid.uuid4()),
            alert_type=AlertType.DUPLICATION,
            severity=severity,
            subject=f"Duplicate AI Procurement: {tender_a.buyer_organization} & {tender_b.buyer_organization}",
            summary=summary,
            details=details,
            recommendations=analysis.recommendations,
            tenders=[tender_a, tender_b],
            tender_ids=[tender_a.procurement_notice_id, tender_b.procurement_notice_id],
            duplication_analysis=analysis,
            estimated_savings=analysis.potential_savings,
            affected_departments=[tender_a.buyer_organization, tender_b.buyer_organization],
            recipients=settings.get_internal_recipients(),
        )

        return alert

    def find_consolidation_opportunities(
        self,
        tenders: List[Tender],
        min_cluster_size: int = 2
    ) -> List[Alert]:
        """
        Find opportunities for consolidating multiple similar tenders.

        Uses clustering to identify groups of related procurements.

        Args:
            tenders: List of tenders to analyze
            min_cluster_size: Minimum tenders per cluster

        Returns:
            List of consolidation opportunity alerts
        """
        from src.utils.similarity import cluster_similar_tenders

        if len(tenders) < min_cluster_size:
            return []

        self.logger.info(f"Finding consolidation opportunities among {len(tenders)} tenders")

        # Generate embeddings
        tender_dicts = [
            {
                'title': t.title,
                'description': t.description,
                'buyer_organization': t.buyer_organization,
            }
            for t in tenders
        ]

        embeddings = generate_batch_embeddings(tender_dicts)

        # Cluster tenders
        clusters = cluster_similar_tenders(
            tender_dicts,
            embeddings,
            threshold=self.threshold_medium
        )

        # Create alerts for each cluster
        alerts = []
        for cluster in clusters:
            if len(cluster) >= min_cluster_size:
                cluster_tenders = [tenders[i] for i in cluster]
                alert = self._create_consolidation_alert(cluster_tenders)
                alerts.append(alert)

        self.logger.info(f"Created {len(alerts)} consolidation opportunity alerts")

        return alerts

    def _create_consolidation_alert(
        self,
        cluster_tenders: List[Tender]
    ) -> Alert:
        """
        Create a consolidation opportunity alert.

        Args:
            cluster_tenders: List of similar tenders in cluster

        Returns:
            Alert object
        """
        departments = list(set(t.buyer_organization for t in cluster_tenders))
        total_value = sum(t.get_estimated_value() or 0 for t in cluster_tenders)
        estimated_savings = total_value * 0.2  # 20% savings from consolidation

        summary = (
            f"{len(cluster_tenders)} departments are procuring similar AI capabilities. "
            f"Total value: £{total_value:,.0f}. "
            f"Potential savings: £{estimated_savings:,.0f}."
        )

        details = f"""CONSOLIDATION OPPORTUNITY

{len(cluster_tenders)} similar procurements identified:

"""

        for tender in cluster_tenders:
            details += f"""
- {tender.buyer_organization}
  Title: {tender.title}
  Value: £{tender.get_estimated_value() or 0:,.0f}
  Published: {tender.publication_date.strftime('%Y-%m-%d')}
  Notice ID: {tender.procurement_notice_id}
"""

        details += f"""
CONSOLIDATION ANALYSIS:
- Total Combined Value: £{total_value:,.0f}
- Estimated Savings (20%): £{estimated_savings:,.0f}
- Affected Departments: {len(departments)}

RECOMMENDATIONS:
1. Coordinate with all departments to explore joint procurement
2. Consider establishing a framework agreement for shared use
3. Identify a lead department to manage consolidated procurement
4. Assess timing constraints and alignment opportunities
"""

        alert = Alert(
            alert_id=str(uuid.uuid4()),
            alert_type=AlertType.CONSOLIDATION_OPPORTUNITY,
            severity=AlertSeverity.HIGH,
            subject=f"Consolidation Opportunity: {len(cluster_tenders)} Similar AI Procurements",
            summary=summary,
            details=details,
            recommendations=[
                "Coordinate cross-department procurement",
                "Explore framework agreement",
                "Assign lead department",
            ],
            tenders=cluster_tenders,
            tender_ids=[t.procurement_notice_id for t in cluster_tenders],
            estimated_savings=estimated_savings,
            affected_departments=departments,
            recipients=settings.get_internal_recipients(),
        )

        return alert
