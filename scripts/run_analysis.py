#!/usr/bin/env python3
"""
Procure CLI - Government AI Procurement Intelligence System

Main command-line interface for running procurement analysis.

Usage:
    python scripts/run_analysis.py --fetch --days=7
    python scripts/run_analysis.py --analyse --threshold=0.85
    python scripts/run_analysis.py --sample
    python scripts/run_analysis.py --full-pipeline
"""

import argparse
import json
import logging
import sys
from datetime import datetime, timedelta
from pathlib import Path
from typing import List

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.ingestion.ocds_client import OCDSClient, fetch_mock_tenders
from src.processing.filter import TenderFilter
from src.processing.analyse import DuplicationAnalyser
from src.processing.inform import AlertManager
from src.models.tender import Tender
from src.config import settings

# Set up logging
logging.basicConfig(
    level=getattr(logging, settings.log_level),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def load_sample_data() -> List[Tender]:
    """Load sample tender data from JSON file."""
    sample_file = Path(__file__).parent.parent / 'data' / 'sample' / 'sample_tenders.json'

    logger.info(f"Loading sample data from {sample_file}")

    with open(sample_file, 'r') as f:
        data = json.load(f)

    tenders = []
    for item in data:
        try:
            tender = Tender(**item)
            tenders.append(tender)
        except Exception as e:
            logger.error(f"Failed to parse tender: {e}")

    logger.info(f"Loaded {len(tenders)} sample tenders")
    return tenders


def fetch_tenders(days: int = 7, use_mock: bool = False) -> List[Tender]:
    """
    Fetch recent tenders.

    Args:
        days: Number of days to look back
        use_mock: Use mock data instead of API

    Returns:
        List of tenders
    """
    if use_mock:
        logger.info("Using mock tender data")
        return fetch_mock_tenders(count=10)

    client = OCDSClient()
    end_date = datetime.now()
    start_date = end_date - timedelta(days=days)

    logger.info(f"Fetching tenders from {start_date} to {end_date}")

    try:
        tenders = client.fetch_and_parse_tenders(
            start_date=start_date,
            end_date=end_date,
            limit=100
        )
        logger.info(f"Fetched {len(tenders)} tenders")
        return tenders
    except Exception as e:
        logger.error(f"Failed to fetch tenders: {e}")
        logger.info("Falling back to mock data")
        return fetch_mock_tenders(count=10)


def filter_tenders(tenders: List[Tender], fast_mode: bool = False) -> List[Tender]:
    """
    Filter and classify tenders.

    Args:
        tenders: List of tenders
        fast_mode: Use fast keyword-only classification

    Returns:
        List of AI-related tenders
    """
    logger.info(f"Filtering {len(tenders)} tenders (fast_mode={fast_mode})")

    filter_component = TenderFilter()
    ai_tenders = filter_component.filter_and_classify(tenders, use_fast_mode=fast_mode)

    logger.info(f"Identified {len(ai_tenders)} AI-related tenders")

    # Print category distribution
    categories = filter_component.get_category_counts(ai_tenders)
    logger.info("Category distribution:")
    for category, count in sorted(categories.items(), key=lambda x: x[1], reverse=True):
        logger.info(f"  {category}: {count}")

    return ai_tenders


def analyse_duplicates(tenders: List[Tender], threshold: float = 0.70):
    """
    Analyse tenders for duplications.

    Args:
        tenders: List of tenders
        threshold: Similarity threshold
    """
    logger.info(f"Analysing {len(tenders)} tenders for duplications")

    analyser = DuplicationAnalyser()
    alerts = analyser.detect_duplicates(tenders, threshold=threshold)

    logger.info(f"Detected {len(alerts)} duplication alerts")

    # Print summary
    for alert in alerts:
        logger.info(f"\n{'-' * 80}")
        logger.info(f"Alert: {alert.subject}")
        logger.info(f"Severity: {alert.severity.value}")
        logger.info(f"Summary: {alert.summary}")
        if alert.duplication_analysis:
            logger.info(
                f"Risk Score: {alert.duplication_analysis.duplication_risk_score}/100"
            )
            if alert.estimated_savings:
                logger.info(f"Potential Savings: £{alert.estimated_savings:,.0f}")

    return alerts


def send_alerts(alerts: List, dry_run: bool = True):
    """
    Send alerts to stakeholders.

    Args:
        alerts: List of alerts
        dry_run: Don't actually send
    """
    logger.info(f"Sending {len(alerts)} alerts (dry_run={dry_run})")

    alert_manager = AlertManager()
    sent_count = alert_manager.send_alerts(alerts, dry_run=dry_run)

    logger.info(f"Sent {sent_count} alerts")


def run_full_pipeline(
    days: int = 7,
    threshold: float = 0.70,
    fast_mode: bool = False,
    dry_run: bool = True,
    use_sample: bool = False
):
    """
    Run the complete analysis pipeline.

    Args:
        days: Days to look back for tenders
        threshold: Duplication threshold
        fast_mode: Use fast classification
        dry_run: Don't actually send alerts
        use_sample: Use sample data
    """
    logger.info("=" * 80)
    logger.info("PROCURE - Government AI Procurement Intelligence System")
    logger.info("=" * 80)

    # Step 1: Fetch tenders
    logger.info("\n[STEP 1] Fetching tenders...")
    if use_sample:
        tenders = load_sample_data()
    else:
        tenders = fetch_tenders(days=days, use_mock=True)  # Using mock for demo

    # Step 2: Filter and classify
    logger.info("\n[STEP 2] Filtering and classifying tenders...")
    ai_tenders = filter_tenders(tenders, fast_mode=fast_mode)

    if len(ai_tenders) == 0:
        logger.warning("No AI-related tenders found. Exiting.")
        return

    # Step 3: Analyse for duplications
    logger.info("\n[STEP 3] Analysing for duplications...")
    alerts = analyse_duplicates(ai_tenders, threshold=threshold)

    if len(alerts) == 0:
        logger.info("No duplications detected.")
        return

    # Step 4: Send alerts
    logger.info("\n[STEP 4] Sending alerts...")
    send_alerts(alerts, dry_run=dry_run)

    logger.info("\n" + "=" * 80)
    logger.info("ANALYSIS COMPLETE")
    logger.info("=" * 80)
    logger.info(f"Total tenders processed: {len(tenders)}")
    logger.info(f"AI-related tenders: {len(ai_tenders)}")
    logger.info(f"Duplication alerts: {len(alerts)}")

    # Calculate total potential savings
    total_savings = sum(a.estimated_savings or 0 for a in alerts)
    if total_savings > 0:
        logger.info(f"Total potential savings: £{total_savings:,.0f}")


def main():
    """Main CLI entry point."""
    parser = argparse.ArgumentParser(
        description='Procure - Government AI Procurement Intelligence System'
    )

    # Actions
    parser.add_argument(
        '--fetch',
        action='store_true',
        help='Fetch recent tenders'
    )
    parser.add_argument(
        '--analyse',
        action='store_true',
        help='Analyse tenders for duplications'
    )
    parser.add_argument(
        '--sample',
        action='store_true',
        help='Use sample data'
    )
    parser.add_argument(
        '--full-pipeline',
        action='store_true',
        help='Run complete analysis pipeline'
    )

    # Options
    parser.add_argument(
        '--days',
        type=int,
        default=7,
        help='Number of days to look back (default: 7)'
    )
    parser.add_argument(
        '--threshold',
        type=float,
        default=0.70,
        help='Duplication similarity threshold (default: 0.70)'
    )
    parser.add_argument(
        '--fast',
        action='store_true',
        help='Use fast keyword-only classification'
    )
    parser.add_argument(
        '--send',
        action='store_true',
        help='Actually send alerts (default is dry-run)'
    )
    parser.add_argument(
        '--verbose',
        action='store_true',
        help='Enable verbose logging'
    )

    args = parser.parse_args()

    # Set logging level
    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)

    # Execute actions
    try:
        if args.full_pipeline or (not args.fetch and not args.analyse):
            # Default: run full pipeline
            run_full_pipeline(
                days=args.days,
                threshold=args.threshold,
                fast_mode=args.fast,
                dry_run=not args.send,
                use_sample=args.sample
            )

        elif args.fetch:
            tenders = fetch_tenders(days=args.days)
            logger.info(f"Fetched {len(tenders)} tenders")

        elif args.analyse:
            if args.sample:
                tenders = load_sample_data()
            else:
                tenders = fetch_tenders(days=args.days)

            ai_tenders = filter_tenders(tenders, fast_mode=args.fast)
            alerts = analyse_duplicates(ai_tenders, threshold=args.threshold)

            if not args.send:
                logger.info("Use --send to actually send alerts")

    except KeyboardInterrupt:
        logger.info("\nInterrupted by user")
        sys.exit(0)
    except Exception as e:
        logger.error(f"Error: {e}", exc_info=True)
        sys.exit(1)


if __name__ == '__main__':
    main()
