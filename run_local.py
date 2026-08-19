"""
Run the report generation + Teams post locally, without deploying anything.
Useful for testing your BigQuery export and Teams webhook before you deploy
the Cloud Function.

Usage:
  export GOOGLE_APPLICATION_CREDENTIALS=/path/to/service-account-key.json
  export TARGET_PROJECT_ID=my-gcp-project
  export BQ_DATASET=billing_export
  export BQ_TABLE=gcp_billing_export_v1_XXXXXX_XXXXXX_XXXXXX
  export TEAMS_WEBHOOK_URL="https://.../workflows/..."
  python run_local.py
"""

from billing import fetch_billing_report
from teams_notify import post_to_teams

if __name__ == "__main__":
    report = fetch_billing_report()
    print(f"Target project:   {report.target_project}")
    print(f"This week ({report.this_week_start}): {report.this_week_cost:,.2f} {report.currency}")
    print(f"Last week ({report.last_week_start}): {report.last_week_cost:,.2f} {report.currency}")
    if report.delta_pct is not None:
        print(f"Change: {report.delta_abs:+,.2f} ({report.delta_pct:+.1f}%)")
    else:
        print("Change: N/A (no spend last week)")
    print("Top services:")
    for s in report.top_services:
        print(f"  - {s.service}: {s.cost:,.2f}")

    post_to_teams(report)
    print("\nPosted to Teams.")
