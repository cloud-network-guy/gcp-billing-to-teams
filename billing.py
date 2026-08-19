"""
Queries the GCP Billing BigQuery export for a specific project and returns
weekly cost totals plus a per-service breakdown, so we can compute
week-over-week trends.
"""

from __future__ import annotations

import datetime as dt
from dataclasses import dataclass

from google.cloud import bigquery

#from config import config


@dataclass
class WeeklyTotal:
    week_start: dt.date
    cost: float
    currency: str


@dataclass
class ServiceCost:
    service: str
    cost: float


@dataclass
class BillingReport:
    target_project: str
    currency: str
    this_week_start: dt.date
    this_week_cost: float
    last_week_start: dt.date
    last_week_cost: float
    prior_weeks: list[WeeklyTotal]  # trailing weeks for a small sparkline/history
    top_services: list[ServiceCost]  # top services for the most recent complete week

    @property
    def delta_abs(self) -> float:
        return self.this_week_cost - self.last_week_cost

    @property
    def delta_pct(self) -> float | None:
        if self.last_week_cost == 0:
            return None
        return (self.delta_abs / self.last_week_cost) * 100


def _client() -> bigquery.Client:
    # If GOOGLE_APPLICATION_CREDENTIALS is set (local runs), the client
    # picks it up automatically. In Cloud Functions, the attached runtime
    # service account is used automatically — no key file needed.
    return bigquery.Client(project=config.BILLING_EXPORT_PROJECT)


def _monday_on_or_before(d: dt.date) -> dt.date:
    return d - dt.timedelta(days=d.weekday())


def fetch_billing_report(as_of: dt.date | None = None, weeks_of_history: int = 6) -> BillingReport:
    """
    Fetches weekly cost totals (Mon-Sun) for the target project, covering the
    most recent COMPLETE week and `weeks_of_history` prior weeks, plus a
    service-level breakdown for the most recent complete week.

    "Most recent complete week" = the last Mon-Sun period that has fully
    elapsed, so a run on any day of the current week always compares two
    full, comparable weeks rather than a partial one.
    """
    today = as_of or dt.date.today()
    this_week_monday = _monday_on_or_before(today)
    # Most recent COMPLETE week ends the day before this week started.
    last_complete_week_start = this_week_monday - dt.timedelta(days=7)
    range_start = last_complete_week_start - dt.timedelta(weeks=weeks_of_history)
    range_end = this_week_monday  # exclusive

    client = _client()

    weekly_query = f"""
        SELECT
          DATE_TRUNC(DATE(usage_start_time), WEEK(MONDAY)) AS week_start,
          SUM(cost)
            + SUM(IFNULL((SELECT SUM(c.amount) FROM UNNEST(credits) AS c), 0))
            AS net_cost,
          ANY_VALUE(currency) AS currency
        FROM {config.billing_table_fqn}
        WHERE project.id = @project_id
          AND DATE(usage_start_time) >= @range_start
          AND DATE(usage_start_time) < @range_end
        GROUP BY week_start
        ORDER BY week_start
    """

    services_query = f"""
        SELECT
          service.description AS service,
          SUM(cost)
            + SUM(IFNULL((SELECT SUM(c.amount) FROM UNNEST(credits) AS c), 0))
            AS net_cost
        FROM {config.billing_table_fqn}
        WHERE project.id = @project_id
          AND DATE(usage_start_time) >= @last_week_start
          AND DATE(usage_start_time) < @this_week_start
        GROUP BY service
        HAVING net_cost > 0
        ORDER BY net_cost DESC
        LIMIT 5
    """

    job_config = bigquery.QueryJobConfig(
        query_parameters=[
            bigquery.ScalarQueryParameter("project_id", "STRING", config.TARGET_PROJECT_ID),
            bigquery.ScalarQueryParameter("range_start", "DATE", range_start),
            bigquery.ScalarQueryParameter("range_end", "DATE", range_end),
        ]
    )
    weekly_rows = list(client.query(weekly_query, job_config=job_config).result())

    if not weekly_rows:
        raise RuntimeError(
            f"No billing rows found for project '{config.TARGET_PROJECT_ID}' "
            f"between {range_start} and {range_end}. Check that the project ID "
            f"and billing export table are correct, and that the export has "
            f"data for this range."
        )

    weekly_totals = {
        row.week_start: WeeklyTotal(row.week_start, float(row.net_cost), row.currency)
        for row in weekly_rows
    }
    currency = weekly_rows[0].currency

    this_week_cost = weekly_totals.get(
        last_complete_week_start, WeeklyTotal(last_complete_week_start, 0.0, currency)
    ).cost
    prev_week_start = last_complete_week_start - dt.timedelta(days=7)
    last_week_cost = weekly_totals.get(
        prev_week_start, WeeklyTotal(prev_week_start, 0.0, currency)
    ).cost

    prior_weeks = sorted(weekly_totals.values(), key=lambda w: w.week_start)

    services_job_config = bigquery.QueryJobConfig(
        query_parameters=[
            bigquery.ScalarQueryParameter("project_id", "STRING", config.TARGET_PROJECT_ID),
            bigquery.ScalarQueryParameter("last_week_start", "DATE", last_complete_week_start),
            bigquery.ScalarQueryParameter("this_week_start", "DATE", this_week_monday),
        ]
    )
    service_rows = list(
        client.query(services_query, job_config=services_job_config).result()
    )
    top_services = [ServiceCost(r.service, float(r.net_cost)) for r in service_rows]

    return BillingReport(
        target_project=config.TARGET_PROJECT_ID,
        currency=currency,
        this_week_start=last_complete_week_start,
        this_week_cost=this_week_cost,
        last_week_start=prev_week_start,
        last_week_cost=last_week_cost,
        prior_weeks=prior_weeks,
        top_services=top_services,
    )
