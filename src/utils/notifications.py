"""
Utilities for sending notifications via Slack and email.
"""

import logging
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from typing import List, Dict, Any, Optional

from slack_sdk import WebClient
from slack_sdk.errors import SlackApiError

from src.config import settings

logger = logging.getLogger(__name__)


class SlackNotifier:
    """
    Send notifications via Slack.
    """

    def __init__(self, bot_token: Optional[str] = None):
        """
        Initialize Slack notifier.

        Args:
            bot_token: Slack bot token (defaults to settings)
        """
        self.bot_token = bot_token or settings.slack_bot_token
        self.client = WebClient(token=self.bot_token) if self.bot_token else None
        self.logger = logging.getLogger(__name__)

    def send_message(
        self,
        channel: str,
        text: str,
        blocks: Optional[List[Dict[str, Any]]] = None
    ) -> bool:
        """
        Send a message to Slack channel.

        Args:
            channel: Channel name (e.g., '#procure-alerts')
            text: Message text (fallback)
            blocks: Slack Block Kit blocks for rich formatting

        Returns:
            True if successful
        """
        if not self.client:
            self.logger.warning("Slack client not configured - skipping notification")
            return False

        try:
            response = self.client.chat_postMessage(
                channel=channel,
                text=text,
                blocks=blocks if blocks else None
            )

            self.logger.info(f"Sent Slack message to {channel}")
            return True

        except SlackApiError as e:
            self.logger.error(f"Failed to send Slack message: {e.response['error']}")
            return False
        except Exception as e:
            self.logger.error(f"Unexpected error sending Slack message: {e}")
            return False

    def format_alert_blocks(self, alert_data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        Format alert as Slack Block Kit blocks.

        Args:
            alert_data: Alert data dictionary

        Returns:
            List of Slack blocks
        """
        severity_emoji = {
            'CRITICAL': '🚨',
            'HIGH': '⚠️',
            'MEDIUM': '📊',
            'LOW': 'ℹ️',
        }

        emoji = severity_emoji.get(alert_data.get('severity', ''), '📋')

        blocks = [
            {
                "type": "header",
                "text": {
                    "type": "plain_text",
                    "text": f"{emoji} {alert_data.get('subject', 'Alert')}"
                }
            },
            {
                "type": "section",
                "fields": [
                    {
                        "type": "mrkdwn",
                        "text": f"*Priority:*\n{alert_data.get('severity', 'UNKNOWN')}"
                    },
                    {
                        "type": "mrkdwn",
                        "text": f"*Type:*\n{alert_data.get('alert_type', 'UNKNOWN')}"
                    },
                ]
            },
            {
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": alert_data.get('summary', 'No summary available')
                }
            },
        ]

        # Add estimated savings if present
        if alert_data.get('estimated_savings'):
            blocks[1]['fields'].extend([
                {
                    "type": "mrkdwn",
                    "text": f"*Estimated Savings:*\n£{alert_data['estimated_savings']:,.0f}"
                },
                {
                    "type": "mrkdwn",
                    "text": f"*Risk Score:*\n{alert_data.get('duplication_risk_score', 'N/A')}/100"
                }
            ])

        # Add affected departments
        if alert_data.get('affected_departments'):
            departments = ', '.join(alert_data['affected_departments'][:3])
            if len(alert_data['affected_departments']) > 3:
                departments += f" +{len(alert_data['affected_departments']) - 3} more"

            blocks.append({
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": f"*Affected Departments:*\n{departments}"
                }
            })

        # Add dashboard link if present
        if alert_data.get('dashboard_link'):
            blocks.append({
                "type": "actions",
                "elements": [
                    {
                        "type": "button",
                        "text": {"type": "plain_text", "text": "View Details"},
                        "url": alert_data['dashboard_link'],
                        "style": "primary"
                    }
                ]
            })

        return blocks


class EmailNotifier:
    """
    Send notifications via email.
    """

    def __init__(
        self,
        smtp_host: Optional[str] = None,
        smtp_port: Optional[int] = None,
        from_email: Optional[str] = None,
        password: Optional[str] = None
    ):
        """
        Initialize email notifier.

        Args:
            smtp_host: SMTP server host
            smtp_port: SMTP server port
            from_email: Sender email address
            password: Email password
        """
        self.smtp_host = smtp_host or settings.email_smtp_host
        self.smtp_port = smtp_port or settings.email_smtp_port
        self.from_email = from_email or settings.email_from
        self.password = password or settings.email_password
        self.logger = logging.getLogger(__name__)

    def send_email(
        self,
        to_addresses: List[str],
        subject: str,
        body_text: str,
        body_html: Optional[str] = None
    ) -> bool:
        """
        Send an email.

        Args:
            to_addresses: List of recipient email addresses
            subject: Email subject
            body_text: Plain text body
            body_html: HTML body (optional)

        Returns:
            True if successful
        """
        if not self.password:
            self.logger.warning("Email not configured - skipping notification")
            self.logger.info(f"Would send email to {to_addresses}: {subject}")
            return False

        try:
            # Create message
            msg = MIMEMultipart('alternative')
            msg['Subject'] = subject
            msg['From'] = self.from_email
            msg['To'] = ', '.join(to_addresses)

            # Attach parts
            part1 = MIMEText(body_text, 'plain')
            msg.attach(part1)

            if body_html:
                part2 = MIMEText(body_html, 'html')
                msg.attach(part2)

            # Send email
            with smtplib.SMTP(self.smtp_host, self.smtp_port) as server:
                server.starttls()
                server.login(self.from_email, self.password)
                server.send_message(msg)

            self.logger.info(f"Sent email to {', '.join(to_addresses)}")
            return True

        except Exception as e:
            self.logger.error(f"Failed to send email: {e}")
            return False

    def format_alert_email(
        self,
        alert_data: Dict[str, Any]
    ) -> tuple[str, str]:
        """
        Format alert as email (text and HTML).

        Args:
            alert_data: Alert data dictionary

        Returns:
            Tuple of (text_body, html_body)
        """
        # Text version
        text = f"""
{alert_data.get('subject', 'Alert')}

Priority: {alert_data.get('severity', 'UNKNOWN')}
Type: {alert_data.get('alert_type', 'UNKNOWN')}

SUMMARY:
{alert_data.get('summary', 'No summary available')}

DETAILS:
{alert_data.get('details', 'No details available')}

RECOMMENDATIONS:
"""
        for i, rec in enumerate(alert_data.get('recommendations', []), 1):
            text += f"{i}. {rec}\n"

        text += f"""
---
This alert was automatically generated by Procure.
View full details: {alert_data.get('dashboard_link', 'N/A')}
Provide feedback: procure-feedback@i.ai.gov.uk
"""

        # HTML version
        html = f"""
<html>
<head>
    <style>
        body {{ font-family: Arial, sans-serif; line-height: 1.6; }}
        .header {{ background-color: #1e3a8a; color: white; padding: 20px; }}
        .content {{ padding: 20px; }}
        .severity {{ font-weight: bold; padding: 5px 10px; border-radius: 3px; }}
        .CRITICAL {{ background-color: #dc2626; color: white; }}
        .HIGH {{ background-color: #ea580c; color: white; }}
        .MEDIUM {{ background-color: #2563eb; color: white; }}
        .LOW {{ background-color: #64748b; color: white; }}
        .summary {{ background-color: #f1f5f9; padding: 15px; margin: 15px 0; }}
        .details {{ margin: 20px 0; }}
        .recommendations {{ background-color: #ecfdf5; padding: 15px; }}
        .footer {{ background-color: #f8fafc; padding: 15px; margin-top: 20px; font-size: 0.9em; }}
    </style>
</head>
<body>
    <div class="header">
        <h1>{alert_data.get('subject', 'Alert')}</h1>
    </div>

    <div class="content">
        <p>
            <strong>Priority:</strong>
            <span class="severity {alert_data.get('severity', '')}">{alert_data.get('severity', 'UNKNOWN')}</span>
            &nbsp;&nbsp;
            <strong>Type:</strong> {alert_data.get('alert_type', 'UNKNOWN')}
        </p>

        <div class="summary">
            <h2>Summary</h2>
            <p>{alert_data.get('summary', 'No summary available')}</p>
        </div>

        <div class="details">
            <h2>Details</h2>
            <pre>{alert_data.get('details', 'No details available')}</pre>
        </div>

        <div class="recommendations">
            <h2>Recommendations</h2>
            <ol>
"""

        for rec in alert_data.get('recommendations', []):
            html += f"                <li>{rec}</li>\n"

        html += f"""
            </ol>
        </div>
    </div>

    <div class="footer">
        <p>This alert was automatically generated by Procure.</p>
        <p>
            <a href="{alert_data.get('dashboard_link', '#')}">View full details</a> |
            <a href="mailto:procure-feedback@i.ai.gov.uk">Provide feedback</a>
        </p>
    </div>
</body>
</html>
"""

        return text, html


# Global notifier instances
_slack_notifier: Optional[SlackNotifier] = None
_email_notifier: Optional[EmailNotifier] = None


def get_slack_notifier() -> SlackNotifier:
    """Get or create global Slack notifier instance."""
    global _slack_notifier
    if _slack_notifier is None:
        _slack_notifier = SlackNotifier()
    return _slack_notifier


def get_email_notifier() -> EmailNotifier:
    """Get or create global email notifier instance."""
    global _email_notifier
    if _email_notifier is None:
        _email_notifier = EmailNotifier()
    return _email_notifier
