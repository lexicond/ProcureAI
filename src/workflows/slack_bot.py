"""
Slack Bot for Government Tender Intelligence.

Posts new AI tenders and duplication alerts to Slack automatically.
"""

import logging
from datetime import datetime
from typing import List, Dict, Any, Optional
from slack_sdk import WebClient
from slack_sdk.errors import SlackApiError

from src.models.tender import Tender
from src.models.alert import Alert, AlertSeverity
from src.config import settings

logger = logging.getLogger(__name__)


class TenderSlackBot:
    """
    Automated Slack bot for posting tender intelligence.
    """

    def __init__(self, token: Optional[str] = None):
        """Initialize Slack bot."""
        self.token = token or settings.slack_bot_token
        self.client = WebClient(token=self.token) if self.token else None
        self.alerts_channel = settings.slack_channel_alerts
        self.briefings_channel = settings.slack_channel_briefings
        self.logger = logging.getLogger(__name__)

    def post_new_tenders(
        self,
        tenders: List[Tender],
        channel: Optional[str] = None
    ) -> bool:
        """
        Post new AI-related tenders to Slack.

        Args:
            tenders: List of new AI tenders to post
            channel: Slack channel (defaults to alerts channel)

        Returns:
            True if successful
        """
        if not self.client:
            self.logger.warning("Slack client not configured")
            return False

        channel = channel or self.alerts_channel

        if not tenders:
            self.logger.info("No new tenders to post")
            return True

        try:
            # Group by category for better organization
            by_category = {}
            for tender in tenders:
                if tender.ai_classification:
                    cat = tender.ai_classification.category.value
                    if cat not in by_category:
                        by_category[cat] = []
                    by_category[cat].append(tender)

            # Post summary header
            header_blocks = self._create_summary_header(tenders, by_category)
            self.client.chat_postMessage(
                channel=channel,
                text=f"🔍 {len(tenders)} New AI Tenders Detected",
                blocks=header_blocks
            )

            # Post individual tenders (max 10 to avoid spam)
            for i, tender in enumerate(tenders[:10]):
                blocks = self._create_tender_blocks(tender)
                self.client.chat_postMessage(
                    channel=channel,
                    text=f"New tender: {tender.title}",
                    blocks=blocks,
                    unfurl_links=False
                )

                # Small delay to avoid rate limits
                if i > 0 and i % 3 == 0:
                    import time
                    time.sleep(1)

            # If more than 10, post a summary
            if len(tenders) > 10:
                self.client.chat_postMessage(
                    channel=channel,
                    text=f"📋 Plus {len(tenders) - 10} more tenders (view full list in briefing)"
                )

            self.logger.info(f"Posted {len(tenders)} tenders to Slack")
            return True

        except SlackApiError as e:
            self.logger.error(f"Slack API error: {e.response['error']}")
            return False
        except Exception as e:
            self.logger.error(f"Failed to post tenders: {e}")
            return False

    def post_duplication_alert(
        self,
        alert: Alert,
        channel: Optional[str] = None
    ) -> bool:
        """
        Post a duplication alert to Slack.

        Args:
            alert: Duplication alert to post
            channel: Slack channel (defaults to alerts channel)

        Returns:
            True if successful
        """
        if not self.client:
            self.logger.warning("Slack client not configured")
            return False

        channel = channel or self.alerts_channel

        try:
            blocks = self._create_duplication_alert_blocks(alert)

            self.client.chat_postMessage(
                channel=channel,
                text=f"🚨 Duplication Alert: {alert.subject}",
                blocks=blocks
            )

            self.logger.info(f"Posted duplication alert to Slack: {alert.subject}")
            return True

        except SlackApiError as e:
            self.logger.error(f"Slack API error: {e.response['error']}")
            return False
        except Exception as e:
            self.logger.error(f"Failed to post alert: {e}")
            return False

    def post_weekly_briefing(
        self,
        summary_data: Dict[str, Any],
        channel: Optional[str] = None
    ) -> bool:
        """
        Post weekly intelligence briefing to Slack.

        Args:
            summary_data: Weekly summary statistics and insights
            channel: Slack channel (defaults to briefings channel)

        Returns:
            True if successful
        """
        if not self.client:
            self.logger.warning("Slack client not configured")
            return False

        channel = channel or self.briefings_channel

        try:
            blocks = self._create_weekly_briefing_blocks(summary_data)

            self.client.chat_postMessage(
                channel=channel,
                text=f"📊 Weekly Procurement Intelligence Briefing",
                blocks=blocks
            )

            self.logger.info("Posted weekly briefing to Slack")
            return True

        except SlackApiError as e:
            self.logger.error(f"Slack API error: {e.response['error']}")
            return False
        except Exception as e:
            self.logger.error(f"Failed to post briefing: {e}")
            return False

    def _create_summary_header(
        self,
        tenders: List[Tender],
        by_category: Dict[str, List[Tender]]
    ) -> List[Dict[str, Any]]:
        """Create summary header blocks."""
        total_value = sum(t.get_estimated_value() or 0 for t in tenders)

        blocks = [
            {
                "type": "header",
                "text": {
                    "type": "plain_text",
                    "text": f"🔍 {len(tenders)} New AI Tenders Detected"
                }
            },
            {
                "type": "section",
                "fields": [
                    {
                        "type": "mrkdwn",
                        "text": f"*Total Tenders:*\n{len(tenders)}"
                    },
                    {
                        "type": "mrkdwn",
                        "text": f"*Total Value:*\n£{total_value:,.0f}"
                    },
                    {
                        "type": "mrkdwn",
                        "text": f"*Categories:*\n{len(by_category)}"
                    },
                    {
                        "type": "mrkdwn",
                        "text": f"*Date:*\n{datetime.now().strftime('%Y-%m-%d')}"
                    }
                ]
            },
            {
                "type": "divider"
            }
        ]

        # Add category breakdown
        if by_category:
            category_text = "*Category Breakdown:*\n"
            for cat, cat_tenders in sorted(by_category.items(), key=lambda x: len(x[1]), reverse=True):
                category_text += f"• {cat}: {len(cat_tenders)}\n"

            blocks.append({
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": category_text
                }
            })
            blocks.append({"type": "divider"})

        return blocks

    def _create_tender_blocks(self, tender: Tender) -> List[Dict[str, Any]]:
        """Create Slack blocks for a tender."""
        # Emoji based on category
        category_emoji = {
            "Compute & Infrastructure": "🖥️",
            "Adoption & Deployment": "🚀",
            "Skills & Workforce": "👥",
            "Innovation & Frontier AI": "🔬",
            "Governance, Management & Regulation": "📋",
            "Data Management & Enablement": "📊",
            "Market Confidence & Public Trust": "🤝"
        }

        category = (
            tender.ai_classification.category.value
            if tender.ai_classification
            else "Unknown"
        )
        emoji = category_emoji.get(category, "🔍")

        # Format value
        value = tender.get_estimated_value()
        value_text = f"£{value:,.0f}" if value else "Not disclosed"

        # Confidence indicator
        confidence = (
            tender.ai_classification.confidence
            if tender.ai_classification
            else 0
        )
        confidence_bar = "●" * int(confidence * 5) + "○" * (5 - int(confidence * 5))

        blocks = [
            {
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": f"{emoji} *{tender.title}*\n_{tender.buyer_organization}_"
                }
            },
            {
                "type": "section",
                "fields": [
                    {
                        "type": "mrkdwn",
                        "text": f"*Category:*\n{category}"
                    },
                    {
                        "type": "mrkdwn",
                        "text": f"*Value:*\n{value_text}"
                    },
                    {
                        "type": "mrkdwn",
                        "text": f"*Published:*\n{tender.publication_date.strftime('%Y-%m-%d')}"
                    },
                    {
                        "type": "mrkdwn",
                        "text": f"*Confidence:*\n{confidence_bar} {confidence:.0%}"
                    }
                ]
            }
        ]

        # Add description if available
        if tender.description:
            desc = tender.description[:300] + "..." if len(tender.description) > 300 else tender.description
            blocks.append({
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": f"*Description:*\n{desc}"
                }
            })

        # Add deadline if available
        if tender.submission_deadline:
            blocks.append({
                "type": "context",
                "elements": [
                    {
                        "type": "mrkdwn",
                        "text": f"⏰ *Deadline:* {tender.submission_deadline.strftime('%Y-%m-%d %H:%M')}"
                    }
                ]
            })

        # Add link if available
        if tender.url:
            blocks.append({
                "type": "actions",
                "elements": [
                    {
                        "type": "button",
                        "text": {
                            "type": "plain_text",
                            "text": "View Tender"
                        },
                        "url": tender.url,
                        "style": "primary"
                    }
                ]
            })

        blocks.append({"type": "divider"})

        return blocks

    def _create_duplication_alert_blocks(self, alert: Alert) -> List[Dict[str, Any]]:
        """Create Slack blocks for duplication alert."""
        severity_emoji = {
            AlertSeverity.CRITICAL: "🚨",
            AlertSeverity.HIGH: "⚠️",
            AlertSeverity.MEDIUM: "📊",
            AlertSeverity.LOW: "ℹ️"
        }

        emoji = severity_emoji.get(alert.severity, "📋")

        blocks = [
            {
                "type": "header",
                "text": {
                    "type": "plain_text",
                    "text": f"{emoji} {alert.severity.value} PRIORITY ALERT"
                }
            },
            {
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": f"*{alert.subject}*\n\n{alert.summary}"
                }
            }
        ]

        # Add key metrics
        fields = []
        if alert.estimated_savings:
            fields.append({
                "type": "mrkdwn",
                "text": f"*Potential Savings:*\n£{alert.estimated_savings:,.0f}"
            })

        if alert.duplication_analysis:
            fields.append({
                "type": "mrkdwn",
                "text": f"*Duplication Risk:*\n{alert.duplication_analysis.duplication_risk_score}/100"
            })

        if alert.affected_departments:
            dept_text = ", ".join(alert.affected_departments[:3])
            if len(alert.affected_departments) > 3:
                dept_text += f" +{len(alert.affected_departments) - 3} more"
            fields.append({
                "type": "mrkdwn",
                "text": f"*Affected Departments:*\n{dept_text}"
            })

        if fields:
            blocks.append({
                "type": "section",
                "fields": fields
            })

        # Add affected tenders
        if alert.tenders and len(alert.tenders) >= 2:
            tender_text = "*Affected Tenders:*\n"
            for i, tender in enumerate(alert.tenders[:5], 1):
                value = tender.get_estimated_value()
                value_str = f"£{value:,.0f}" if value else "N/A"
                tender_text += f"{i}. {tender.buyer_organization} - {tender.title[:60]}... ({value_str})\n"

            blocks.append({
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": tender_text
                }
            })

        # Add recommendations
        if alert.recommendations:
            rec_text = "*Recommendations:*\n"
            for i, rec in enumerate(alert.recommendations[:3], 1):
                rec_text += f"{i}. {rec}\n"

            blocks.append({
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": rec_text
                }
            })

        # Add action button
        blocks.append({
            "type": "actions",
            "elements": [
                {
                    "type": "button",
                    "text": {
                        "type": "plain_text",
                        "text": "View Full Analysis"
                    },
                    "url": alert.dashboard_link if alert.dashboard_link else "https://procure.i.ai.gov.uk",
                    "style": "primary"
                }
            ]
        })

        return blocks

    def _create_weekly_briefing_blocks(
        self,
        summary_data: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """Create Slack blocks for weekly briefing."""
        blocks = [
            {
                "type": "header",
                "text": {
                    "type": "plain_text",
                    "text": "📊 Weekly Procurement Intelligence Briefing"
                }
            },
            {
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": f"*Week of {summary_data.get('week_start', 'N/A')}*"
                }
            },
            {
                "type": "divider"
            },
            {
                "type": "section",
                "fields": [
                    {
                        "type": "mrkdwn",
                        "text": f"*Total Tenders:*\n{summary_data.get('total_tenders', 0)}"
                    },
                    {
                        "type": "mrkdwn",
                        "text": f"*AI Tenders:*\n{summary_data.get('ai_tenders', 0)}"
                    },
                    {
                        "type": "mrkdwn",
                        "text": f"*Total Value:*\n£{summary_data.get('total_value', 0):,.0f}"
                    },
                    {
                        "type": "mrkdwn",
                        "text": f"*Duplications:*\n{summary_data.get('duplications_detected', 0)}"
                    }
                ]
            }
        ]

        # Add executive summary if available
        if summary_data.get('executive_summary'):
            blocks.append({
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": f"*Executive Summary:*\n{summary_data['executive_summary']}"
                }
            })

        # Add key insights
        if summary_data.get('key_insights'):
            insights_text = "*Key Insights:*\n"
            for i, insight in enumerate(summary_data['key_insights'][:5], 1):
                insights_text += f"{i}. {insight}\n"

            blocks.append({
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": insights_text
                }
            })

        # Add recommended actions
        if summary_data.get('recommended_actions'):
            actions_text = "*Recommended Actions:*\n"
            for i, action in enumerate(summary_data['recommended_actions'][:5], 1):
                actions_text += f"{i}. {action}\n"

            blocks.append({
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": actions_text
                }
            })

        return blocks


# Global bot instance
_slack_bot: Optional[TenderSlackBot] = None


def get_slack_bot() -> TenderSlackBot:
    """Get or create global Slack bot instance."""
    global _slack_bot
    if _slack_bot is None:
        _slack_bot = TenderSlackBot()
    return _slack_bot
