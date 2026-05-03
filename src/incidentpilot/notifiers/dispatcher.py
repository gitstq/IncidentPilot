"""Notification dispatcher for sending incident alerts to multiple channels.

This module provides a unified interface for dispatching incident notifications
to various messaging platforms including Slack, Feishu (Lark), DingTalk, and
generic webhooks. It uses only Python standard library (urllib.request) for
HTTP communication, ensuring zero external dependencies.

Supported channels:
    - slack: Sends notifications using Slack Block Kit format
    - feishu: Sends notifications using Feishu interactive card format
    - dingtalk: Sends notifications using DingTalk markdown format
    - webhook: Sends notifications as plain JSON payloads

Severity color mapping:
    - critical: red (#FF0000)
    - high: orange (#FFA500)
    - medium: yellow (#FFFF00)
    - low: green (#00FF00)
"""

import json
import logging
import urllib.request
import urllib.error
from typing import Any, Dict, Optional

logger = logging.getLogger(__name__)

# Severity to color mapping
SEVERITY_COLORS: Dict[str, str] = {
    "critical": "#FF0000",
    "high": "#FFA500",
    "medium": "#FFFF00",
    "low": "#00FF00",
}

# Severity to emoji mapping
SEVERITY_EMOJIS: Dict[str, str] = {
    "critical": "\U0001f534",
    "high": "\U0001f7e0",
    "medium": "\U0001f7e1",
    "low": "\U0001f7e2",
}


class NotificationDispatcher:
    """Dispatch incident notifications to various messaging channels.

    This class provides a unified interface for sending formatted incident
    alerts to Slack, Feishu, DingTalk, and generic webhook endpoints.
    Each channel receives appropriately formatted messages.

    Args:
        config: Optional configuration dictionary containing webhook URLs
            and other settings for each channel. Expected structure::

                {
                    "slack": {"webhook_url": "https://hooks.slack.com/..."},
                    "feishu": {"webhook_url": "https://open.feishu.cn/..."},
                    "dingtalk": {"webhook_url": "https://oapi.dingtalk.com/..."},
                    "webhook": {"webhook_url": "https://example.com/..."},
                }

    Example::

        config = {
            "slack": {"webhook_url": "https://hooks.slack.com/services/XXX"},
            "dingtalk": {"webhook_url": "https://oapi.dingtalk.com/robot/send?access_token=XXX"},
        }
        dispatcher = NotificationDispatcher(config)
        dispatcher.send("slack", "Incident Alert", "Service is down", "critical")
    """

    SUPPORTED_CHANNELS = ("slack", "feishu", "dingtalk", "webhook")

    def __init__(self, config: Optional[Dict[str, Any]] = None) -> None:
        """Initialize the dispatcher with optional channel configuration.

        Args:
            config: Dictionary mapping channel names to their configuration.
                Each channel config should contain at least a ``webhook_url`` key.
        """
        self._config = config or {}

    def _get_webhook_url(self, channel: str) -> Optional[str]:
        """Retrieve the webhook URL for a given channel.

        Args:
            channel: The channel name (slack, feishu, dingtalk, webhook).

        Returns:
            The webhook URL string, or None if not configured.
        """
        channel_config = self._config.get(channel, {})
        if isinstance(channel_config, dict):
            return channel_config.get("webhook_url")
        return None

    def _format_slack_payload(
        self, title: str, message: str, severity: str
    ) -> Dict[str, Any]:
        """Format a notification payload for Slack using Block Kit.

        Args:
            title: The notification title.
            message: The notification message body.
            severity: The incident severity level.

        Returns:
            A dictionary representing the Slack Block Kit payload.
        """
        color = SEVERITY_COLORS.get(severity, "#808080")
        emoji = SEVERITY_EMOJIS.get(severity, "\u26aa")
        severity_upper = severity.upper() if severity else "UNKNOWN"

        return {
            "blocks": [
                {
                    "type": "header",
                    "text": {
                        "type": "plain_text",
                        "text": f"{emoji} {title}",
                        "emoji": True,
                    },
                },
                {
                    "type": "section",
                    "fields": [
                        {
                            "type": "mrkdwn",
                            "text": f"*Severity:*\n{severity_upper}",
                        },
                        {
                            "type": "mrkdwn",
                            "text": f"*Status:*\n\u26a0\ufe0f Alert",
                        },
                    ],
                },
                {
                    "type": "divider",
                },
                {
                    "type": "section",
                    "text": {
                        "type": "mrkdwn",
                        "text": message,
                    },
                },
            ],
            "attachments": [
                {
                    "color": color,
                    "blocks": [
                        {
                            "type": "context",
                            "elements": [
                                {
                                    "type": "mrkdwn",
                                    "text": f"IncidentPilot Alert | Severity: {severity_upper}",
                                }
                            ],
                        }
                    ],
                }
            ],
        }

    def _format_feishu_payload(
        self, title: str, message: str, severity: str
    ) -> Dict[str, Any]:
        """Format a notification payload for Feishu (Lark) using interactive card.

        Args:
            title: The notification title.
            message: The notification message body.
            severity: The incident severity level.

        Returns:
            A dictionary representing the Feishu card payload.
        """
        color = SEVERITY_COLORS.get(severity, "grey")
        severity_upper = severity.upper() if severity else "UNKNOWN"

        return {
            "msg_type": "interactive",
            "card": {
                "header": {
                    "title": {
                        "tag": "plain_text",
                        "content": f"\U0001f6a8 {title}",
                    },
                    "template": self._feishu_color_template(severity),
                },
                "elements": [
                    {
                        "tag": "div",
                        "fields": [
                            {
                                "is_short": True,
                                "text": {
                                    "tag": "lark_md",
                                    "content": f"**Severity:**\n{severity_upper}",
                                },
                            },
                            {
                                "is_short": True,
                                "text": {
                                    "tag": "lark_md",
                                    "content": "**Status:**\n\u26a0\ufe0f Alert",
                                },
                            },
                        ],
                    },
                    {
                        "tag": "hr",
                    },
                    {
                        "tag": "div",
                        "text": {
                            "tag": "lark_md",
                            "content": message,
                        },
                    },
                    {
                        "tag": "note",
                        "elements": [
                            {
                                "tag": "plain_text",
                                "content": "IncidentPilot Alert",
                            }
                        ],
                    },
                ],
            },
        }

    @staticmethod
    def _feishu_color_template(severity: str) -> str:
        """Map severity to Feishu card header color template.

        Args:
            severity: The incident severity level.

        Returns:
            A Feishu color template string (red, orange, yellow, green, grey).
        """
        mapping = {
            "critical": "red",
            "high": "orange",
            "medium": "yellow",
            "low": "green",
        }
        return mapping.get(severity, "grey")

    def _format_dingtalk_payload(
        self, title: str, message: str, severity: str
    ) -> Dict[str, Any]:
        """Format a notification payload for DingTalk using markdown.

        Args:
            title: The notification title.
            message: The notification message body.
            severity: The incident severity level.

        Returns:
            A dictionary representing the DingTalk markdown payload.
        """
        color = SEVERITY_COLORS.get(severity, "#808080")
        emoji = SEVERITY_EMOJIS.get(severity, "\u26aa")
        severity_upper = severity.upper() if severity else "UNKNOWN"

        # Escape special markdown characters for DingTalk
        safe_message = message.replace("\n", "\n\n")

        markdown_text = (
            f"### {emoji} {title}\n\n"
            f"**Severity:** {severity_upper}\n\n"
            f"**Status:** \u26a0\ufe0f Alert\n\n"
            f"---\n\n"
            f"{safe_message}"
        )

        return {
            "msgtype": "markdown",
            "markdown": {
                "title": f"\U0001f6a8 {title}",
                "text": markdown_text,
            },
        }

    def _format_webhook_payload(
        self, title: str, message: str, severity: str
    ) -> Dict[str, Any]:
        """Format a notification payload for a generic webhook.

        Args:
            title: The notification title.
            message: The notification message body.
            severity: The incident severity level.

        Returns:
            A plain JSON dictionary payload.
        """
        return {
            "title": title,
            "message": message,
            "severity": severity,
            "source": "IncidentPilot",
            "color": SEVERITY_COLORS.get(severity, "#808080"),
        }

    def _format_payload(
        self, channel: str, title: str, message: str, severity: str
    ) -> Dict[str, Any]:
        """Format the notification payload based on the target channel.

        Args:
            channel: The target channel name.
            title: The notification title.
            message: The notification message body.
            severity: The incident severity level.

        Returns:
            A formatted payload dictionary for the specified channel.

        Raises:
            ValueError: If the channel is not supported.
        """
        formatters = {
            "slack": self._format_slack_payload,
            "feishu": self._format_feishu_payload,
            "dingtalk": self._format_dingtalk_payload,
            "webhook": self._format_webhook_payload,
        }

        formatter = formatters.get(channel)
        if formatter is None:
            raise ValueError(
                f"Unsupported channel: '{channel}'. "
                f"Supported channels: {', '.join(self.SUPPORTED_CHANNELS)}"
            )

        return formatter(title, message, severity)

    def _http_post(self, url: str, payload: Dict[str, Any]) -> bool:
        """Send an HTTP POST request with a JSON payload.

        Args:
            url: The target URL to send the request to.
            payload: The JSON payload to send.

        Returns:
            True if the request was successful, False otherwise.
        """
        try:
            data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            req = urllib.request.Request(
                url,
                data=data,
                headers={"Content-Type": "application/json; charset=utf-8"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=30) as response:
                body = response.read().decode("utf-8", errors="replace")
                logger.debug(
                    "Notification sent to %s, status: %d, response: %s",
                    url,
                    response.status,
                    body[:200],
                )
                return 200 <= response.status < 300
        except urllib.error.URLError as e:
            logger.error("Failed to send notification to %s: %s", url, e)
            return False
        except Exception as e:
            logger.error("Unexpected error sending notification to %s: %s", url, e)
            return False

    def send(
        self,
        channel: str,
        title: str,
        message: str,
        severity: str = "medium",
    ) -> bool:
        """Send a notification to the specified channel.

        Args:
            channel: The target channel (slack, feishu, dingtalk, webhook).
            title: The notification title.
            message: The notification message body.
            severity: The severity level (critical, high, medium, low).

        Returns:
            True if the notification was sent successfully, False otherwise.
        """
        if channel not in self.SUPPORTED_CHANNELS:
            logger.error(
                "Unsupported channel '%s'. Supported: %s",
                channel,
                ", ".join(self.SUPPORTED_CHANNELS),
            )
            return False

        webhook_url = self._get_webhook_url(channel)
        if not webhook_url:
            logger.error(
                "No webhook URL configured for channel '%s'. "
                "Please provide a webhook_url in the config.",
                channel,
            )
            return False

        try:
            payload = self._format_payload(channel, title, message, severity)
        except (ValueError, TypeError) as e:
            logger.error("Failed to format payload for channel '%s': %s", channel, e)
            return False

        return self._http_post(webhook_url, payload)

    def send_investigation_result(self, result: Any) -> bool:
        """Send an investigation result to all configured channels.

        This method extracts information from the investigation result object
        and dispatches notifications to all channels that have a webhook URL
        configured.

        The result object should have the following attributes or methods:
            - ``title`` or ``summary``: The incident title/summary
            - ``severity``: The severity level
            - ``to_dict()``: A method returning a dictionary representation
            - ``root_cause``: The root cause analysis text
            - ``recommendations``: List of recommendations

        Args:
            result: An investigation result object.

        Returns:
            True if at least one notification was sent successfully,
            False if all notifications failed.
        """
        # Extract information from the result object
        try:
            title = getattr(result, "title", None) or getattr(
                result, "summary", "Incident Investigation Result"
            )
            severity = getattr(result, "severity", "medium")
            root_cause = getattr(result, "root_cause", "")
            recommendations = getattr(result, "recommendations", [])

            # Build message
            message_parts = []
            if root_cause:
                message_parts.append(f"**Root Cause:**\n{root_cause}")
            if recommendations:
                recs_text = "\n".join(
                    f"- {r}" for r in recommendations if r
                )
                if recs_text:
                    message_parts.append(f"**Recommendations:**\n{recs_text}")
            message = "\n\n".join(message_parts) if message_parts else "Investigation completed."

        except Exception as e:
            logger.error("Failed to extract information from result: %s", e)
            return False

        # Send to all configured channels
        success_count = 0
        total_channels = 0

        for channel in self.SUPPORTED_CHANNELS:
            webhook_url = self._get_webhook_url(channel)
            if webhook_url:
                total_channels += 1
                if self.send(channel, str(title), message, severity):
                    success_count += 1

        if total_channels == 0:
            logger.warning(
                "No channels configured. Please provide webhook URLs in the config."
            )
            return False

        return success_count > 0
