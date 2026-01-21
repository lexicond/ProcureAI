"""
Component 5: Inform - Alert stakeholders.

Manages alert generation and distribution via email and Slack.
"""

import logging
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional

from src.models.alert import Alert, AlertStatus, AlertSeverity, WeeklyBriefing
from src.models.tender import Tender
from src.utils.notifications import get_slack_notifier, get_email_notifier
from src.utils.llm import get_claude_client
from src.config import settings

logger = logging.getLogger(__name__)


class AlertManager:
    """
    Manages alert generation and distribution.
    """

    def __init__(self):
        """Initialize the alert manager."""
        self.slack = get_slack_notifier()
        self.email = get_email_notifier()
        self.claude = get_claude_client()
        self.logger = logging.getLogger(__name__)

    def route_alert(self, alert: Alert) -> List[str]:
        """
        Determine appropriate recipients for an alert.

        Args:
            alert: Alert to route

        Returns:
            List of recipient email addresses
        """
        recipients = []

        # Always include internal recipients for now
        recipients.extend(settings.get_internal_recipients())

        # External routing (if enabled and approved)
        if settings.enable_external_alerts and alert.approved_for_external:
            # Add department contacts (would come from a database)
            # For now, this is a placeholder
            self.logger.info(
                f"External alerts enabled for: {alert.affected_departments}"
            )

        # Remove duplicates
        recipients = list(set(recipients))

        return recipients

    def send_alert(self, alert: Alert, dry_run: bool = False) -> bool:
        """
        Distribute alert via appropriate channels.

        Args:
            alert: Alert to send
            dry_run: If True, don't actually send (for testing)

        Returns:
            True if successful
        """
        self.logger.info(
            f"Sending {alert.severity.value} {alert.alert_type.value} alert: "
            f"{alert.subject}"
        )

        if dry_run:
            self.logger.info("[DRY RUN] Would send alert to:")
            self.logger.info(f"  Email: {alert.recipients}")
            self.logger.info(f"  Slack: {settings.slack_channel_alerts}")
            return True

        success = True

        # Send via Slack
        try:
            alert_data = self._alert_to_dict(alert)
            blocks = self.slack.format_alert_blocks(alert_data)

            slack_sent = self.slack.send_message(
                channel=settings.slack_channel_alerts,
                text=alert.summary,
                blocks=blocks
            )

            if slack_sent:
                self.logger.info("Sent alert via Slack")
            else:
                self.logger.warning("Failed to send alert via Slack")
                success = False

        except Exception as e:
            self.logger.error(f"Error sending Slack alert: {e}")
            success = False

        # Send via email
        try:
            alert_data = self._alert_to_dict(alert)
            text_body, html_body = self.email.format_alert_email(alert_data)

            email_sent = self.email.send_email(
                to_addresses=alert.recipients,
                subject=alert.to_email_subject(),
                body_text=text_body,
                body_html=html_body
            )

            if email_sent:
                self.logger.info(f"Sent alert via email to {len(alert.recipients)} recipients")
            else:
                self.logger.warning("Failed to send alert via email")
                # Don't mark as failure if email is not configured

        except Exception as e:
            self.logger.error(f"Error sending email alert: {e}")
            # Don't mark as failure - email might not be configured

        # Update alert status
        if success:
            alert.status = AlertStatus.SENT
            alert.sent_at = datetime.now()
        else:
            alert.status = AlertStatus.FAILED

        return success

    def send_alerts(
        self,
        alerts: List[Alert],
        dry_run: bool = False,
        max_alerts: Optional[int] = None
    ) -> int:
        """
        Send multiple alerts.

        Args:
            alerts: List of alerts to send
            dry_run: If True, don't actually send
            max_alerts: Maximum number of alerts to send (to avoid spam)

        Returns:
            Number of alerts successfully sent
        """
        if max_alerts:
            alerts = alerts[:max_alerts]

        self.logger.info(f"Sending {len(alerts)} alerts (dry_run={dry_run})")

        sent_count = 0
        for alert in alerts:
            # Route the alert
            alert.recipients = self.route_alert(alert)

            # Send it
            if self.send_alert(alert, dry_run=dry_run):
                sent_count += 1

        self.logger.info(f"Successfully sent {sent_count}/{len(alerts)} alerts")

        return sent_count

    def generate_weekly_briefing(
        self,
        start_date: datetime,
        end_date: datetime,
        tenders: List[Tender],
        alerts: List[Alert]
    ) -> WeeklyBriefing:
        """
        Generate comprehensive weekly intelligence briefing.

        Args:
            start_date: Week start date
            end_date: Week end date
            tenders: Tenders from the week
            alerts: Alerts from the week

        Returns:
            Weekly briefing
        """
        import uuid

        self.logger.info(f"Generating weekly briefing for {start_date} to {end_date}")

        # Calculate statistics
        total_tenders = len(tenders)
        ai_tenders = len([t for t in tenders if t.is_ai_related()])
        total_value = sum(t.get_estimated_value() or 0 for t in tenders)
        duplications_detected = len([a for a in alerts if a.alert_type.value == 'DUPLICATION'])

        # Top categories
        category_counts = {}
        for tender in tenders:
            if tender.ai_classification:
                cat = tender.ai_classification.category.value
                category_counts[cat] = category_counts.get(cat, 0) + 1

        top_categories = [
            {'name': cat, 'count': count}
            for cat, count in sorted(
                category_counts.items(),
                key=lambda x: x[1],
                reverse=True
            )[:5]
        ]

        # Top departments
        dept_counts = {}
        for tender in tenders:
            dept = tender.buyer_organization
            dept_counts[dept] = dept_counts.get(dept, 0) + 1

        top_departments = [
            {'name': dept, 'count': count}
            for dept, count in sorted(
                dept_counts.items(),
                key=lambda x: x[1],
                reverse=True
            )[:5]
        ]

        # Top suppliers
        supplier_counts = {}
        for tender in tenders:
            if tender.awarded_supplier:
                supplier = tender.awarded_supplier
                supplier_counts[supplier] = supplier_counts.get(supplier, 0) + 1

        top_suppliers = [
            {'name': supplier, 'count': count}
            for supplier, count in sorted(
                supplier_counts.items(),
                key=lambda x: x[1],
                reverse=True
            )[:5]
        ]

        # Filter alerts by severity
        critical_alerts = [a for a in alerts if a.severity == AlertSeverity.CRITICAL]
        high_alerts = [a for a in alerts if a.severity == AlertSeverity.HIGH]

        # Generate narrative with Claude
        week_data = {
            'total_tenders': total_tenders,
            'ai_tenders': ai_tenders,
            'total_value': total_value,
            'duplications_detected': duplications_detected,
            'top_categories': top_categories,
            'top_departments': top_departments,
        }

        alert_dicts = [self._alert_to_dict(a) for a in alerts[:10]]

        try:
            narrative = self.claude.generate_briefing_summary(week_data, alert_dicts)
        except Exception as e:
            self.logger.error(f"Failed to generate briefing narrative: {e}")
            narrative = {
                'executive_summary': 'Unable to generate summary',
                'key_insights': [],
                'recommended_actions': []
            }

        # Create briefing
        briefing = WeeklyBriefing(
            briefing_id=str(uuid.uuid4()),
            week_start=start_date,
            week_end=end_date,
            total_tenders=total_tenders,
            ai_tenders=ai_tenders,
            total_value=total_value,
            duplications_detected=duplications_detected,
            top_categories=top_categories,
            top_departments=top_departments,
            top_suppliers=top_suppliers,
            critical_alerts=critical_alerts,
            high_alerts=high_alerts,
            executive_summary=narrative['executive_summary'],
            key_insights=narrative['key_insights'],
            recommended_actions=narrative['recommended_actions']
        )

        return briefing

    def send_weekly_briefing(
        self,
        briefing: WeeklyBriefing,
        dry_run: bool = False
    ) -> bool:
        """
        Send weekly briefing via email and Slack.

        Args:
            briefing: Weekly briefing to send
            dry_run: If True, don't actually send

        Returns:
            True if successful
        """
        self.logger.info(
            f"Sending weekly briefing for {briefing.week_start} to {briefing.week_end}"
        )

        if dry_run:
            self.logger.info("[DRY RUN] Would send briefing")
            return True

        # Format briefing
        subject = f"Procure Weekly Briefing: {briefing.week_start.strftime('%Y-%m-%d')} to {briefing.week_end.strftime('%Y-%m-%d')}"

        text_body = self._format_briefing_text(briefing)
        html_body = self._format_briefing_html(briefing)

        # Send via email
        try:
            recipients = settings.get_internal_recipients()
            email_sent = self.email.send_email(
                to_addresses=recipients,
                subject=subject,
                body_text=text_body,
                body_html=html_body
            )
        except Exception as e:
            self.logger.error(f"Failed to send briefing email: {e}")
            email_sent = False

        # Send via Slack
        try:
            slack_blocks = self._format_briefing_slack(briefing)
            slack_sent = self.slack.send_message(
                channel=settings.slack_channel_briefings,
                text=subject,
                blocks=slack_blocks
            )
        except Exception as e:
            self.logger.error(f"Failed to send briefing to Slack: {e}")
            slack_sent = False

        return email_sent or slack_sent

    def _alert_to_dict(self, alert: Alert) -> Dict[str, Any]:
        """Convert alert to dictionary for formatting."""
        return {
            'alert_id': alert.alert_id,
            'alert_type': alert.alert_type.value,
            'severity': alert.severity.value,
            'subject': alert.subject,
            'summary': alert.summary,
            'details': alert.details,
            'recommendations': alert.recommendations,
            'estimated_savings': alert.estimated_savings,
            'affected_departments': alert.affected_departments,
            'dashboard_link': alert.dashboard_link,
            'duplication_risk_score': (
                alert.duplication_analysis.duplication_risk_score
                if alert.duplication_analysis
                else None
            ),
        }

    def _format_briefing_text(self, briefing: WeeklyBriefing) -> str:
        """Format briefing as plain text."""
        text = f"""
PROCURE WEEKLY BRIEFING
{briefing.week_start.strftime('%Y-%m-%d')} to {briefing.week_end.strftime('%Y-%m-%d')}

EXECUTIVE SUMMARY:
{briefing.executive_summary}

WEEKLY STATISTICS:
- Total Tenders: {briefing.total_tenders}
- AI-Related Tenders: {briefing.ai_tenders}
- Total Value: £{briefing.total_value:,.0f}
- Duplications Detected: {briefing.duplications_detected}

TOP AI CATEGORIES:
"""
        for cat in briefing.top_categories:
            text += f"- {cat['name']}: {cat['count']} tenders\n"

        text += "\nTOP DEPARTMENTS:\n"
        for dept in briefing.top_departments:
            text += f"- {dept['name']}: {dept['count']} tenders\n"

        text += "\nKEY INSIGHTS:\n"
        for i, insight in enumerate(briefing.key_insights, 1):
            text += f"{i}. {insight}\n"

        text += "\nRECOMMENDED ACTIONS:\n"
        for i, action in enumerate(briefing.recommended_actions, 1):
            text += f"{i}. {action}\n"

        text += f"\nCRITICAL ALERTS: {len(briefing.critical_alerts)}\n"
        text += f"HIGH PRIORITY ALERTS: {len(briefing.high_alerts)}\n"

        return text

    def _format_briefing_html(self, briefing: WeeklyBriefing) -> str:
        """Format briefing as HTML."""
        # Simplified HTML - can be enhanced
        return f"<html><body><pre>{self._format_briefing_text(briefing)}</pre></body></html>"

    def _format_briefing_slack(self, briefing: WeeklyBriefing) -> List[Dict[str, Any]]:
        """Format briefing as Slack blocks."""
        blocks = [
            {
                "type": "header",
                "text": {
                    "type": "plain_text",
                    "text": f"📊 Weekly Briefing: {briefing.week_start.strftime('%Y-%m-%d')} to {briefing.week_end.strftime('%Y-%m-%d')}"
                }
            },
            {
                "type": "section",
                "fields": [
                    {"type": "mrkdwn", "text": f"*Total Tenders:*\n{briefing.total_tenders}"},
                    {"type": "mrkdwn", "text": f"*AI Tenders:*\n{briefing.ai_tenders}"},
                    {"type": "mrkdwn", "text": f"*Total Value:*\n£{briefing.total_value:,.0f}"},
                    {"type": "mrkdwn", "text": f"*Duplications:*\n{briefing.duplications_detected}"},
                ]
            },
            {
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": f"*Executive Summary:*\n{briefing.executive_summary}"
                }
            },
        ]

        return blocks
