"""Step 0: prove that login, YouTube and BigQuery all work before loading anything.

  python -m gamagazine_bi.check_setup
"""
from __future__ import annotations

from datetime import date, timedelta

from google.cloud import bigquery
from googleapiclient.discovery import build

from .analytics_reports import REPORTS_BY_NAME, ReportUnavailable, run_report
from .auth import get_bigquery_credentials, get_credentials
from .bq import Warehouse
from .config import load_config


def main() -> None:
    cfg = load_config()
    print("1/4 Logging in (a browser window opens the first time)...")
    creds = get_credentials(cfg)
    print(f"    OK. Token saved at {cfg.token_file}")

    print("2/4 YouTube Data API...")
    youtube = build("youtube", "v3", credentials=creds, cache_discovery=False)
    ch = youtube.channels().list(part="snippet,statistics", mine=True).execute()
    if not ch.get("items"):
        raise SystemExit("    No channel on this account. Delete secrets/token.json and log in "
                         "again, choosing the Gamagazine channel/Brand Account.")
    item = ch["items"][0]
    print(f"    OK. Channel: {item['snippet']['title']} | subscribers: "
          f"{item['statistics'].get('subscriberCount')} | videos: "
          f"{item['statistics'].get('videoCount')}")

    print("3/4 YouTube Analytics API (last 7 days, channel totals + revenue)...")
    analytics = build("youtubeAnalytics", "v2", credentials=creds, cache_discovery=False)
    end = date.today() - timedelta(days=cfg.data_lag_days)
    start = end - timedelta(days=6)
    for name in ("channel_daily", "channel_revenue_daily"):
        try:
            rows, used = run_report(analytics, REPORTS_BY_NAME[name], start, end)
            views = sum(r.get("views", 0) or 0 for r in rows)
            rev = sum(r.get("estimatedRevenue", 0) or 0 for r in rows)
            extra = f"views={views}" if name == "channel_daily" else f"revenue={rev:.2f}"
            print(f"    OK. {name}: {len(rows)} days, {extra}, metrics used: {len(used)}")
        except ReportUnavailable as exc:
            print(f"    PROBLEM with {name}: {exc}")

    print("4/4 BigQuery...")
    wh = Warehouse(bigquery.Client(project=cfg.gcp_project_id,
                                   credentials=get_bigquery_credentials(cfg, creds)),
                   cfg.bq_dataset_raw, cfg.bq_location)
    wh.ensure_dataset()
    print(f"    OK. Dataset {wh.dataset_id} ready in {cfg.bq_location}.")
    print("\nAll good. Next: python -m gamagazine_bi.ingest --mode backfill --limit-videos 3")


if __name__ == "__main__":
    main()
