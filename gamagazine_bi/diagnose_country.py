"""Experiment: why do country views add up to only ~32% of daily views?

Asks YouTube the same question in different ways for your TOP video (lifetime views)
and prints the totals side by side. Change one thing at a time = controlled experiment.

  python -m gamagazine_bi.diagnose_country
  python -m gamagazine_bi.diagnose_country --video VIDEO_ID   (test a specific video)
"""
from __future__ import annotations

import argparse
from datetime import date, timedelta

from .auth import build_service, get_credentials
from .config import load_config


def total(analytics, start, end, dimensions=None, filters=None, metrics="views"):
    params = dict(ids="channel==MINE", startDate=start.isoformat(), endDate=end.isoformat(),
                  metrics=metrics)
    if dimensions:
        params["dimensions"] = dimensions
    if filters:
        params["filters"] = filters
    resp = analytics.reports().query(**params).execute(num_retries=3)
    headers = [h["name"] for h in resp.get("columnHeaders", [])]
    rows = resp.get("rows", []) or []
    i = headers.index("views")
    return sum(r[i] or 0 for r in rows), len(rows)


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--video")
    args = p.parse_args()

    cfg = load_config()
    creds = get_credentials(cfg)
    analytics = build_service("youtubeAnalytics", "v2", creds)
    end = date.today() - timedelta(days=cfg.data_lag_days)
    start = cfg.channel_start_date

    vid = args.video
    if not vid:
        resp = analytics.reports().query(
            ids="channel==MINE", startDate=start.isoformat(), endDate=end.isoformat(),
            metrics="views", dimensions="video", sort="-views", maxResults=1,
        ).execute(num_retries=3)
        vid = resp["rows"][0][0]
    f = f"video=={vid}"
    print(f"Video: {vid}   period {start} -> {end}\n")

    results = []
    results.append(("1. No dimension (plain lifetime total)", *total(analytics, start, end, None, f)))
    results.append(("2. By day (like video_daily)", *total(analytics, start, end, "day", f)))
    results.append(("3. By country, one lifetime request (like video_country)",
                    *total(analytics, start, end, "country", f)))

    # 4. By country, one request per calendar year, then added up
    yearly, rows = 0, 0
    for y in range(start.year, end.year + 1):
        ys, ye = max(start, date(y, 1, 1)), min(end, date(y, 12, 31))
        t, n = total(analytics, ys, ye, "country", f)
        yearly += t
        rows += n
    results.append(("4. By country, one request per year, summed", yearly, rows))

    # 5. Channel level (no video filter): lifetime by country vs plain total
    results.append(("5. Whole channel, plain total", *total(analytics, start, end)))
    results.append(("6. Whole channel, by country", *total(analytics, start, end, "country")))

    base = results[0][1] or 1
    print(f"{'Method':62} {'views':>12} {'rows':>6} {'% of #1':>8}")
    for name, views, n in results[:4]:
        print(f"{name:62} {views:>12,} {n:>6} {100 * views / base:>7.1f}%")
    cbase = results[4][1] or 1
    for name, views, n in results[4:]:
        print(f"{name:62} {views:>12,} {n:>6} {100 * views / cbase:>7.1f}%")


if __name__ == "__main__":
    main()
