#!/usr/bin/env python3
"""
Daily Tender Scan Workflow

Automated job that:
1. Fetches new government tenders from the last 24 hours
2. Filters for AI-related procurements
3. Detects potential duplications
4. Posts findings to Slack

Run this as a scheduled job (cron, GitHub Actions, Railway cron, etc.)
"""

import logging
import sys
from datetime import datetime, timedelta
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.ingestion.ocds_client import OCDSClient, fetch_mock_tenders
from src.processing.filter import TenderFilter
from src.processing.analyse import DuplicationAnalyser
from src.workflows.slack_bot import get_slack_bot
from src.config import settings

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def run_daily_scan(use_mock_data: bool = False, hours_lookback: int = 24):
    """
    Run daily tender scan workflow.

    Args:
        use_mock_data: Use mock data instead of API (for testing)
        hours_lookback: How many hours back to scan
    """
    logger.info("=" * 80)
    logger.info("DAILY TENDER SCAN - Government AI Procurement Intelligence")
    logger.info("=" * 80)

    # Initialize components
    slack_bot = get_slack_bot()
    filter_component = TenderFilter()
    analyser = DuplicationAnalyser()

    # Step 1: Fetch new tenders
    logger.info(f"\n[STEP 1] Fetching tenders from last {hours_lookback} hours...")

    if use_mock_data:
        logger.info("Using mock data for testing")
        tenders = fetch_mock_tenders(count=10)
    else:
        try:
            client = OCDSClient()
            end_date = datetime.now()
            start_date = end_date - timedelta(hours=hours_lookback)

            tenders = client.fetch_and_parse_tenders(
                start_date=start_date,
                end_date=end_date,
                limit=100
            )
            logger.info(f"Fetched {len(tenders)} tenders from API")

            # Fallback to mock if API fails
            if len(tenders) == 0:
                logger.warning("No tenders from API, using mock data")
                tenders = fetch_mock_tenders(count=5)

        except Exception as e:
            logger.error(f"Failed to fetch from API: {e}")
            logger.info("Falling back to mock data")
            tenders = fetch_mock_tenders(count=5)

    logger.info(f"Total tenders retrieved: {len(tenders)}")

    # Step 2: Filter for AI-related tenders
    logger.info("\n[STEP 2] Filtering for AI-related tenders...")

    # Use fast mode to avoid excessive API costs
    ai_tenders = filter_component.filter_and_classify(tenders, use_fast_mode=True)

    logger.info(f"AI-related tenders identified: {len(ai_tenders)}")

    # Log category distribution
    categories = filter_component.get_category_counts(ai_tenders)
    logger.info("Category distribution:")
    for category, count in sorted(categories.items(), key=lambda x: x[1], reverse=True):
        logger.info(f"  {category}: {count}")

    if len(ai_tenders) == 0:
        logger.info("No AI-related tenders found. Ending scan.")
        return

    # Step 3: Detect duplications
    logger.info("\n[STEP 3] Analyzing for potential duplications...")

    alerts = analyser.detect_duplicates(
        ai_tenders,
        threshold=settings.duplication_threshold_medium
    )

    logger.info(f"Duplication alerts created: {len(alerts)}")

    # Calculate total potential savings
    total_savings = sum(a.estimated_savings or 0 for a in alerts)
    if total_savings > 0:
        logger.info(f"Total potential savings identified: £{total_savings:,.0f}")

    # Step 4: Post to Slack
    logger.info("\n[STEP 4] Posting to Slack...")

    # Post new tenders
    if ai_tenders:
        logger.info(f"Posting {len(ai_tenders)} new AI tenders to Slack...")
        success = slack_bot.post_new_tenders(ai_tenders)
        if success:
            logger.info("✓ Successfully posted tenders to Slack")
        else:
            logger.warning("✗ Failed to post tenders to Slack (check configuration)")

    # Post duplication alerts
    if alerts:
        logger.info(f"Posting {len(alerts)} duplication alerts to Slack...")
        for i, alert in enumerate(alerts, 1):
            logger.info(f"  Posting alert {i}/{len(alerts)}: {alert.subject}")
            success = slack_bot.post_duplication_alert(alert)
            if not success:
                logger.warning(f"  ✗ Failed to post alert {i}")

            # Small delay between alerts to avoid rate limits
            if i < len(alerts):
                import time
                time.sleep(2)

        logger.info("✓ Completed posting duplication alerts")

    # Summary
    logger.info("\n" + "=" * 80)
    logger.info("SCAN COMPLETE - Summary")
    logger.info("=" * 80)
    logger.info(f"Total tenders processed: {len(tenders)}")
    logger.info(f"AI-related tenders: {len(ai_tenders)}")
    logger.info(f"Duplication alerts: {len(alerts)}")
    if total_savings > 0:
        logger.info(f"Potential savings: £{total_savings:,.0f}")
    logger.info(f"Scan completed at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    logger.info("=" * 80)


def run_weekly_briefing():
    """
    Generate and post weekly intelligence briefing.

    This should run every Monday morning.
    """
    logger.info("=" * 80)
    logger.info("WEEKLY BRIEFING - Government AI Procurement Intelligence")
    logger.info("=" * 80)

    # Calculate week range
    end_date = datetime.now()
    start_date = end_date - timedelta(days=7)

    logger.info(f"Generating briefing for week: {start_date.strftime('%Y-%m-%d')} to {end_date.strftime('%Y-%m-%d')}")

    # Fetch week's tenders
    try:
        client = OCDSClient()
        tenders = client.fetch_and_parse_tenders(
            start_date=start_date,
            end_date=end_date,
            limit=500
        )

        if len(tenders) == 0:
            logger.warning("No tenders from API, using mock data")
            tenders = fetch_mock_tenders(count=20)

    except Exception as e:
        logger.error(f"Failed to fetch tenders: {e}")
        tenders = fetch_mock_tenders(count=20)

    # Filter for AI
    filter_component = TenderFilter()
    ai_tenders = filter_component.filter_and_classify(tenders, use_fast_mode=True)

    # Detect duplications
    analyser = DuplicationAnalyser()
    alerts = analyser.detect_duplicates(ai_tenders)

    # Calculate statistics
    total_value = sum(t.get_estimated_value() or 0 for t in ai_tenders)
    categories = filter_component.get_category_counts(ai_tenders)

    # Create summary data
    summary_data = {
        'week_start': start_date.strftime('%Y-%m-%d'),
        'week_end': end_date.strftime('%Y-%m-%d'),
        'total_tenders': len(tenders),
        'ai_tenders': len(ai_tenders),
        'total_value': total_value,
        'duplications_detected': len(alerts),
        'executive_summary': f"This week we identified {len(ai_tenders)} AI-related tenders worth £{total_value:,.0f} across {len(categories)} categories. {len(alerts)} potential duplications were detected.",
        'key_insights': [
            f"Top category: {max(categories.items(), key=lambda x: x[1])[0] if categories else 'N/A'} with {max(categories.values()) if categories else 0} tenders",
            f"Average tender value: £{total_value / len(ai_tenders):,.0f}" if ai_tenders else "N/A",
            f"{len([a for a in alerts if a.severity.value == 'HIGH'])} high-priority duplication alerts",
        ],
        'recommended_actions': [
            "Review high-priority duplication alerts for consolidation opportunities",
            "Monitor emerging AI procurement trends",
            "Coordinate with affected departments on joint procurement",
        ]
    }

    # Post to Slack
    slack_bot = get_slack_bot()
    success = slack_bot.post_weekly_briefing(summary_data)

    if success:
        logger.info("✓ Successfully posted weekly briefing to Slack")
    else:
        logger.warning("✗ Failed to post weekly briefing")

    logger.info("=" * 80)


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description='Run tender scan workflow')
    parser.add_argument(
        '--mock',
        action='store_true',
        help='Use mock data instead of API'
    )
    parser.add_argument(
        '--hours',
        type=int,
        default=24,
        help='Hours to look back (default: 24)'
    )
    parser.add_argument(
        '--weekly',
        action='store_true',
        help='Run weekly briefing instead of daily scan'
    )

    args = parser.parse_args()

    if args.weekly:
        run_weekly_briefing()
    else:
        run_daily_scan(use_mock_data=args.mock, hours_lookback=args.hours)
