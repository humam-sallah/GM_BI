"""Central configuration, read from the .env file in the project root."""
from __future__ import annotations

import os
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_ROOT / ".env")

# Read-only YouTube access only. BigQuery uses its own identity (a service account),
# see auth.get_bigquery_credentials, so the YouTube login never needs BigQuery rights.
SCOPES = [
    "https://www.googleapis.com/auth/youtube.readonly",
    "https://www.googleapis.com/auth/yt-analytics.readonly",
    "https://www.googleapis.com/auth/yt-analytics-monetary.readonly",
]


@dataclass(frozen=True)
class Config:
    gcp_project_id: str
    bq_dataset_raw: str
    bq_location: str
    client_secret_file: Path
    token_file: Path
    bq_service_account_file: Path
    channel_start_date: date
    data_lag_days: int
    video_batch_size: int


def _path(value: str) -> Path:
    p = Path(value)
    return p if p.is_absolute() else PROJECT_ROOT / p


def load_config() -> Config:
    missing = [k for k in ("GCP_PROJECT_ID",) if not os.getenv(k)]
    if missing:
        raise SystemExit(
            f"Missing settings in .env: {', '.join(missing)}. "
            "Copy .env.example to .env and fill it in."
        )
    return Config(
        gcp_project_id=os.environ["GCP_PROJECT_ID"],
        bq_dataset_raw=os.getenv("BQ_DATASET_RAW", "raw_youtube"),
        bq_location=os.getenv("BQ_LOCATION", "EU"),
        client_secret_file=_path(os.getenv("CLIENT_SECRET_FILE", "secrets/client_secret.json")),
        token_file=_path(os.getenv("TOKEN_FILE", "secrets/token.json")),
        bq_service_account_file=_path(
            os.getenv("BQ_SERVICE_ACCOUNT_FILE", "secrets/bq_service_account.json")),
        channel_start_date=date.fromisoformat(os.getenv("CHANNEL_START_DATE", "2018-07-01")),
        data_lag_days=int(os.getenv("DATA_LAG_DAYS", "3")),
        video_batch_size=int(os.getenv("VIDEO_BATCH_SIZE", "25")),
    )
