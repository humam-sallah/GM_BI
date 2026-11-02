"""YouTube Analytics API v2: report definitions and a robust query helper.

Each Report describes ONE raw table in BigQuery.

granularity:
  "daily"  -> one row per day (dimension `day`); refreshed by --mode daily (rolling window)
  "window" -> aggregated over a period (period_start/period_end columns);
              lifetime in --mode backfill, previous full month in --mode monthly

scope:
  "channel" -> one query for the whole channel
  "video"   -> one query per video (filter video==ID)

fallback_metrics: if YouTube rejects the metric combination (HTTP 400), the query is
retried with this smaller list instead of failing the whole run. Missing columns stay NULL.
optional: if even the fallback fails, the report is skipped with a warning.
"""
from __future__ import annotations

import time
from dataclasses import dataclass, field
from datetime import date
from typing import Any

from googleapiclient.errors import HttpError

CORE = [
    "views",
    "estimatedMinutesWatched",
    "averageViewDuration",
    "averageViewPercentage",
    "subscribersGained",
    "subscribersLost",
    "likes",
    "comments",
    "shares",
]
REVENUE = [
    "estimatedRevenue",
    "estimatedAdRevenue",
    "grossRevenue",
    "monetizedPlaybacks",
    "playbackBasedCpm",
    "adImpressions",
    "cpm",
]
REVENUE_MIN = ["estimatedRevenue", "monetizedPlaybacks", "playbackBasedCpm"]

# All money is requested in euros so it matches YouTube Studio (API default is USD).
REVENUE_CURRENCY = "EUR"
MONETARY_METRICS = {
    "estimatedRevenue", "estimatedAdRevenue", "grossRevenue",
    "estimatedRedPartnerRevenue", "playbackBasedCpm", "cpm",
}


@dataclass(frozen=True)
class Report:
    name: str
    dimensions: list[str]
    metrics: list[str]
    granularity: str  # "daily" | "window"
    scope: str  # "channel" | "video"
    extra_filter: str | None = None
    sort: str | None = None
    max_results: int | None = None
    fallback_metrics: list[str] | None = None
    optional: bool = False
    description: str = ""
    tags: list[str] = field(default_factory=list)


REPORTS: list[Report] = [
    # ---------- channel level ----------
    Report("channel_daily", ["day"], CORE, "daily", "channel",
           fallback_metrics=["views", "estimatedMinutesWatched", "subscribersGained", "subscribersLost"],
           description="Channel totals per day (used to reconcile video-level sums)."),
    Report("channel_revenue_daily", ["day"], REVENUE, "daily", "channel",
           fallback_metrics=REVENUE_MIN,
           description="Channel revenue per day."),
    # Channel-level geography: ~89% of views covered, vs ~32-44% for per-video country data
    # (YouTube restricts finer slices for privacy). Use these for region totals and RPM.
    Report("channel_country", ["country"],
           ["views", "estimatedMinutesWatched", "averageViewDuration"],
           "window", "channel",
           description="Channel views and watch time per country for the period."),
    Report("channel_country_revenue", ["country"],
           ["estimatedRevenue", "monetizedPlaybacks", "playbackBasedCpm"],
           "window", "channel", fallback_metrics=["estimatedRevenue"],
           description="Channel revenue per country for the period."),
    Report("channel_demographics", ["ageGroup", "gender"], ["viewerPercentage"],
           "window", "channel",
           description="Channel viewer % by age group and gender for the period (use --mode yearly)."),
    # Studio shows view duration by age; the API may or may not allow it -> optional (skipped if refused)
    Report("channel_age_duration", ["ageGroup"],
           ["viewerPercentage", "averageViewDuration", "averageViewPercentage"],
           "window", "channel", optional=True,
           fallback_metrics=["averageViewDuration", "averageViewPercentage"],
           description="Average view duration and % viewed by age group for the period (use --mode yearly)."),
    # ---------- video level, daily ----------
    Report("video_daily", ["day"], CORE, "daily", "video",
           fallback_metrics=["views", "estimatedMinutesWatched", "averageViewDuration",
                             "subscribersGained", "subscribersLost"],
           description="Core performance per video per day."),
    Report("video_revenue_daily", ["day"], REVENUE, "daily", "video",
           fallback_metrics=REVENUE_MIN,
           description="Revenue per video per day."),
    Report("video_impressions_daily", ["day"],
           ["videoThumbnailImpressions", "videoThumbnailImpressionsClickRate"],
           "daily", "video", optional=True,
           description="Thumbnail impressions and CTR per video per day (newer API metrics)."),
    Report("video_traffic_source_daily", ["day", "insightTrafficSourceType"],
           ["views", "estimatedMinutesWatched"], "daily", "video",
           description="Views per traffic source (search, suggested, external…) per video per day."),
    # ---------- video level, window ----------
    # Views and revenue are queried SEPARATELY: when revenue is requested in the same
    # geography query, YouTube returns a restricted view count (~32% of real views).
    Report("video_country", ["country"],
           ["views", "estimatedMinutesWatched", "averageViewDuration"],
           "window", "video",
           description="Views and watch time per country per video for the period."),
    Report("video_country_revenue", ["country"],
           ["estimatedRevenue", "monetizedPlaybacks", "playbackBasedCpm"],
           "window", "video",
           fallback_metrics=["estimatedRevenue"],
           description="Revenue per country per video for the period."),
    Report("video_demographics", ["ageGroup", "gender"], ["viewerPercentage"],
           "window", "video",
           description="Share of signed-in viewers by age group and gender (percent, not counts)."),
    Report("video_search_terms", ["insightTrafficSourceDetail"],
           ["views", "estimatedMinutesWatched"], "window", "video",
           extra_filter="insightTrafficSourceType==YT_SEARCH", sort="-views", max_results=25,
           description="Top 25 YouTube search terms per video for the period."),
]
REPORTS_BY_NAME = {r.name: r for r in REPORTS}

INTEGER_METRICS = {
    "views", "estimatedMinutesWatched", "averageViewDuration", "subscribersGained",
    "subscribersLost", "likes", "comments", "shares", "monetizedPlaybacks",
    "adImpressions", "videoThumbnailImpressions",
}


class ReportUnavailable(Exception):
    """Raised when YouTube rejects a report even with fallback metrics."""


def run_report(
    analytics, report: Report, start: date, end: date, video_id: str | None = None
) -> tuple[list[dict[str, Any]], list[str]]:
    """Run one query. Returns (rows as dicts, metrics actually used)."""
    attempts = [report.metrics] + ([report.fallback_metrics] if report.fallback_metrics else [])
    last_error: Exception | None = None
    for metrics in attempts:
        try:
            return _query(analytics, report, metrics, start, end, video_id), metrics
        except HttpError as exc:
            status = getattr(exc.resp, "status", None)
            if status in (400, 403):
                last_error = exc
                continue  # try the fallback metric list
            raise
    raise ReportUnavailable(f"{report.name}: {_short(last_error)}")


def _query(analytics, report, metrics, start, end, video_id) -> list[dict[str, Any]]:
    filters = []
    if report.scope == "video":
        filters.append(f"video=={video_id}")
    if report.extra_filter:
        filters.append(report.extra_filter)
    params: dict[str, Any] = {
        "ids": "channel==MINE",
        "startDate": start.isoformat(),
        "endDate": end.isoformat(),
        "dimensions": ",".join(report.dimensions),
        "metrics": ",".join(metrics),
    }
    if filters:
        params["filters"] = ";".join(filters)
    if any(m in MONETARY_METRICS for m in metrics):
        # The API returns money in USD unless told otherwise; Studio shows EUR.
        params["currency"] = REVENUE_CURRENCY
    if report.sort:
        params["sort"] = report.sort
    if report.max_results:
        params["maxResults"] = report.max_results

    for attempt in range(6):
        try:
            resp = analytics.reports().query(**params).execute(num_retries=3)
            break
        except HttpError as exc:
            status = getattr(exc.resp, "status", None)
            if status in (429, 500, 503) and attempt < 5:
                time.sleep(2 ** attempt)  # quota / server hiccup: back off and retry
                continue
            raise
    headers = [h["name"] for h in resp.get("columnHeaders", [])]
    return [dict(zip(headers, row)) for row in resp.get("rows", []) or []]


def _short(exc: Exception | None) -> str:
    if exc is None:
        return "unknown error"
    text = str(exc)
    return text if len(text) < 300 else text[:300] + "…"
