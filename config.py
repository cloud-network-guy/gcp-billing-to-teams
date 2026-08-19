"""
Configuration loaded from environment variables.

When deployed as a Cloud Function, set these as runtime environment variables
(via `gcloud functions deploy --set-env-vars=...` or, better, --set-secrets
for the webhook URL). When running locally, you can put them in a `.env`
file and load it with `python-dotenv` (see README).
"""

import os


class Config:
    # The GCP project whose *costs* you want to track (the "billed" project).
    TARGET_PROJECT_ID: str = os.environ["TARGET_PROJECT_ID"]

    # The project that HOSTS the BigQuery billing export dataset.
    # Often the same as TARGET_PROJECT_ID, but billing export is frequently
    # centralized in a separate "billing" or "ops" project.
    BILLING_EXPORT_PROJECT: str = os.environ.get(
        "BILLING_EXPORT_PROJECT", TARGET_PROJECT_ID
    )

    # Dataset + table for the standard usage cost export.
    # Table name looks like: gcp_billing_export_v1_XXXXXX_XXXXXX_XXXXXX
    BQ_DATASET: str = os.environ["BQ_DATASET"]
    BQ_TABLE: str = os.environ["BQ_TABLE"]

    # Path to a service-account JSON key file. Only needed for LOCAL runs.
    # Leave unset when deployed as a Cloud Function — the function's
    # attached runtime service account is used automatically instead, which
    # is more secure than embedding a key file.
    HOMEDIR: str = os.environ["HOME"]
    GOOGLE_APPLICATION_CREDENTIALS: str = os.environ.get(
        "GOOGLE_APPLICATION_CREDENTIALS", f"${HOMEDIR}/.config/gcloud/application_default_credentials.json"
    )

    # Power Automate Workflows webhook URL for the target Teams channel.
    # (Legacy "Office 365 Connector" webhooks are being retired by Microsoft
    # — see https://learn.microsoft.com/microsoftteams/platform/webhooks-and-connectors/)
    TEAMS_WEBHOOK_URL: str = os.environ["TEAMS_WEBHOOK_URL"]

    # Optional display name used in the Teams card title.
    PROJECT_DISPLAY_NAME: str = os.environ.get(
        "PROJECT_DISPLAY_NAME", TARGET_PROJECT_ID
    )

    @property
    def billing_table_fqn(self) -> str:
        return (
            f"`{self.BILLING_EXPORT_PROJECT}.{self.BQ_DATASET}.{self.BQ_TABLE}`"
        )


config = Config()
