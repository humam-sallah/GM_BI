"""Google OAuth login.

First run: opens your browser, you pick the Google account that owns Gamagazine,
and a token is saved to secrets/token.json. Later runs reuse and refresh that token.

On GitHub Actions (Phase 4) the token comes from the GOOGLE_TOKEN_JSON secret instead.
"""
from __future__ import annotations

import json
import os

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow

from .config import SCOPES, Config


def get_credentials(cfg: Config) -> Credentials:
    # 1) Automation: token passed in as an environment variable.
    token_env = os.getenv("GOOGLE_TOKEN_JSON")
    if token_env:
        creds = Credentials.from_authorized_user_info(json.loads(token_env), SCOPES)
        if not creds.valid:
            creds.refresh(Request())
        return creds

    # 2) Local: reuse the saved token if it is still usable.
    creds = None
    if cfg.token_file.exists():
        creds = Credentials.from_authorized_user_file(str(cfg.token_file), SCOPES)
    if creds and creds.valid:
        return creds
    if creds and creds.expired and creds.refresh_token:
        try:
            creds.refresh(Request())
            _save(cfg, creds)
            return creds
        except Exception as exc:  # token revoked or expired (e.g. 7-day Testing limit)
            print(f"Saved token could not be refreshed ({exc}). Logging in again...")

    # 3) Local: interactive browser login.
    if not cfg.client_secret_file.exists():
        raise SystemExit(
            f"OAuth client file not found at {cfg.client_secret_file}.\n"
            "Download the Desktop-app client JSON from Google Cloud and save it there."
        )
    flow = InstalledAppFlow.from_client_secrets_file(str(cfg.client_secret_file), SCOPES)
    creds = flow.run_local_server(port=0, access_type="offline", prompt="consent")
    _save(cfg, creds)
    return creds


def build_service(name: str, version: str, creds: Credentials, timeout: int = 60):
    """Google API client with a network timeout.

    Without a timeout, a request whose answer never arrives waits forever.
    With it, the request fails after `timeout` seconds and execute(num_retries=...)
    retries it automatically.
    """
    import google_auth_httplib2
    import httplib2
    from googleapiclient.discovery import build

    http = google_auth_httplib2.AuthorizedHttp(creds, http=httplib2.Http(timeout=timeout))
    return build(name, version, http=http, cache_discovery=False)


def get_bigquery_credentials(cfg: Config, youtube_creds: Credentials):
    """BigQuery login.

    YouTube is read as the channel (which may be a Brand Account), but a Brand Account
    has no rights in your Google Cloud project. So BigQuery uses its own identity:
    a service account (a robot user inside the project) with BigQuery roles.

    Order: BQ_SERVICE_ACCOUNT_JSON env var (automation) -> key file in secrets/.
    The YouTube login is read-only and has no BigQuery rights, so there is no fallback.
    """
    from google.oauth2 import service_account

    bq_scopes = ["https://www.googleapis.com/auth/bigquery"]
    sa_env = os.getenv("BQ_SERVICE_ACCOUNT_JSON")
    if sa_env:
        return service_account.Credentials.from_service_account_info(
            json.loads(sa_env), scopes=bq_scopes)
    if cfg.bq_service_account_file.exists():
        return service_account.Credentials.from_service_account_file(
            str(cfg.bq_service_account_file), scopes=bq_scopes)
    raise FileNotFoundError(
        f"No BigQuery service account key found at {cfg.bq_service_account_file}.\n"
        "Put the key file there, or set the BQ_SERVICE_ACCOUNT_JSON environment variable.")


def _save(cfg: Config, creds: Credentials) -> None:
    cfg.token_file.parent.mkdir(parents=True, exist_ok=True)
    cfg.token_file.write_text(creds.to_json(), encoding="utf-8")
