"""
Posts a weekly billing summary to a Microsoft Teams channel via a
Power Automate "Workflows" incoming webhook (the current, supported
replacement for the retired Office 365 Connector webhooks).

Setup (one-time, in Teams):
  1. In the target channel: "..." -> Workflows -> search "webhook"
     -> "Post to a channel when a webhook request is received".
  2. Follow the prompts, pick the channel, and copy the generated URL.
  3. Put that URL in the TEAMS_WEBHOOK_URL env var / secret.

The workflow expects an Adaptive Card wrapped in the standard
"attachments" envelope.
"""

from __future__ import annotations

#import datetime as dt
from datetime import timedelta
import requests

from billing import BillingReport
#from config import config


def _fmt_money(amount: float, currency: str) -> str:
    return f"{amount:,.2f} {currency}"


def _trend_line(report: BillingReport) -> tuple[str, str]:
    """Returns (arrow_text, color) for the week-over-week trend."""
    pct = report.delta_pct
    if pct is None:
        return ("N/A (no spend last week)", "Default")
    arrow = "▲" if pct > 0 else ("▼" if pct < 0 else "▬")
    color = "Attention" if pct > 0 else ("Good" if pct < 0 else "Default")
    sign = "+" if pct >= 0 else ""
    return (f"{arrow} {sign}{pct:.1f}% vs. prior week", color)


def build_adaptive_card(report: BillingReport) -> dict:
    trend_text, trend_color = _trend_line(report)

    #week_end = report.this_week_start + dt.timedelta(days=6)
    week_end = report.this_week_start + timedelta(days=6)
    facts = [
        {
            "title": "Week of",
            "value": f"{report.this_week_start.strftime('%b %d')} – {week_end.strftime('%b %d, %Y')}",
        },
        {"title": "This week's cost", "value": _fmt_money(report.this_week_cost, report.currency)},
        {"title": "Prior week's cost", "value": _fmt_money(report.last_week_cost, report.currency)},
        {
            "title": "Change",
            "value": f"{_fmt_money(report.delta_abs, report.currency)} ({trend_text})",
        },
    ]

    service_lines = "\n".join(
        f"- {s.service}: {_fmt_money(s.cost, report.currency)}" for s in report.top_services
    ) or "_No per-service data available._"

    history_line = ", ".join(
        f"{w.week_start.strftime('%b %d')}: {w.cost:,.0f}" for w in report.prior_weeks
    )

    card = {
        "type": "AdaptiveCard",
        "$schema": "http://adaptivecards.io/schemas/adaptive-card.json",
        "version": "1.4",
        "body": [
            {
                "type": "TextBlock",
                "text": f"Weekly GCP Billing Report — {config.PROJECT_DISPLAY_NAME}",
                "weight": "Bolder",
                "size": "Medium",
                "wrap": True,
            },
            {
                "type": "FactSet",
                "facts": [{"title": f["title"], "value": f["value"]} for f in facts],
            },
            {
                "type": "TextBlock",
                "text": trend_text,
                "weight": "Bolder",
                "color": trend_color,
                "wrap": True,
            },
            {
                "type": "TextBlock",
                "text": "Top services (this week)",
                "weight": "Bolder",
                "spacing": "Medium",
                "wrap": True,
            },
            {"type": "TextBlock", "text": service_lines, "wrap": True},
            {
                "type": "TextBlock",
                "text": f"6-week history (approx.): {history_line}",
                "isSubtle": True,
                "wrap": True,
                "spacing": "Medium",
                "size": "Small",
            },
        ],
    }

    return {
        "type": "message",
        "attachments": [
            {
                "contentType": "application/vnd.microsoft.card.adaptive",
                "content": card,
            }
        ],
    }


def post_to_teams(report: BillingReport) -> None:
    payload = build_adaptive_card(report)
    resp = requests.post(config.TEAMS_WEBHOOK_URL, json=payload, timeout=15)
    resp.raise_for_status()
