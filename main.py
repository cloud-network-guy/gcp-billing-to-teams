"""
Cloud Function (2nd gen, HTTP-triggered) entry point.

Cloud Scheduler calls this on a weekly cron and the function pulls last
week's billing numbers from BigQuery, computes the week-over-week trend,
and posts a summary card to the configured Teams channel.

Deploy with (see README.md for full instructions):

  gcloud functions deploy weekly-billing-report \\
    --gen2 \\
    --runtime=python312 \\
    --region=us-central1 \\
    --source=. \\
    --entry-point=weekly_billing_report \\
    --trigger-http \\
    --no-allow-unauthenticated \\
    --set-env-vars=TARGET_PROJECT_ID=...,BQ_DATASET=...,BQ_TABLE=... \\
    --set-secrets=TEAMS_WEBHOOK_URL=teams-webhook-url:latest
"""

import functions_framework

from os import environ
from billing import fetch_billing_report
from teams_notify import post_to_teams

ENVIRONMENT_VARIABLES = {
#    'TARGET_PROJECT_ID': "Target Project ID",
#    'TEAMS_WEBHOOK_URL': "Teams Webhook URL",
#    'BQ_DATASET': "BigQuery Dataset",
    'BQ_TABLE': "BigQuery Table",
    'GOOGLE_APPLICATION_CREDENTIALS': "Google Application Credentials",
#    'PROJECT_DISPLAY_NAME': "Project Display Name",
#    'BILLING_EXPORT_PROJECT_ID': "Billing Export Project ID",
}


@property
def billing_table_fqn(self) -> str:
    return (
        f"`{self.BILLING_EXPORT_PROJECT}.{self.BQ_DATASET}.{self.BQ_TABLE}`"
    )


#config = Config()



@functions_framework.http
def weekly_billing_report(request):
    report = fetch_billing_report()
    post_to_teams(report)

    summary = (
        f"Posted billing report for {report.target_project}: "
        f"this week={report.this_week_cost:.2f} {report.currency}, "
        f"last week={report.last_week_cost:.2f} {report.currency}, "
        f"delta={report.delta_abs:+.2f} "
        f"({report.delta_pct:+.1f}%)"
        if report.delta_pct is not None
        else "N/A"
    )
    return {"status": "ok", "summary": summary}, 200

def main():

    from pathlib import Path

    config = {}
    for environment_variable in ENVIRONMENT_VARIABLES.keys():
        config[environment_variable] = environ.get(environment_variable)
    if not config["GOOGLE_APPLICATION_CREDENTIALS"]:
        if homedir := environ.get("HOME", Path.home()):
            config["GOOGLE_APPLICATION_CREDENTIALS"] = f"${homedir}/.config/gcloud/application_default_credentials.json"
    for environment_variable in ENVIRONMENT_VARIABLES.keys():
        assert config.get(environment_variable), f"Environment variable '{environment_variable}' is not set"



