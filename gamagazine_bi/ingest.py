"""Pull YouTube data into BigQuery (Phase 1 of the pipeline).

Usage (from the project root, with the virtual environment active):

  python -m gamagazine_bi.ingest --mode backfill --limit-videos 3   # small test first
  python -m gamagazine_bi.ingest --mode backfill                    # full history (run once)
  python -m gamagazine_bi.ingest --mode daily                       # re-pull last 30 days
  python -m gamagazine_bi.ingest --mode monthly                     # window reports, last full month
  python -m gamagazine_bi.ingest --mode metadata                    # only videos + playlists (fast)
  python -m gamagazine_bi.ingest --mode yearly                      # channel-level window reports, one row-set per calendar year

Options:
  --reports video_daily,video_country   only run these reports
  --days 30                             rolling window for --mode daily
  --limit-videos N                      only the N most recent videos (for testing)
  --video-ids id1,id2                   only these videos (e.g. backfill recovered videos)
"""
from __future__ import annotations

import argparse
import os
import sys
import uuid
from datetime import date, datetime, timedelta, timezone
from typing import Any

from google.cloud import bigquery

from .analytics_reports import REPORTS, REPORTS_BY_NAME, Report, ReportUnavailable, run_report
from .auth import build_service, get_bigquery_credentials, get_credentials
from .bq import Warehouse
from .config import load_config
from .youtube_data import (find_own_videos, get_my_channel, get_playlist_items,
                           get_video_metadata, list_upload_ids)


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Load YouTube data into BigQuery.")
    p.add_argument("--mode", choices=["backfill", "daily", "monthly", "metadata", "yearly"], required=True)
    p.add_argument("--reports", help="Comma-separated report names (default: all for this mode)")
    p.add_argument("--days", type=int, default=30, help="Rolling window for --mode daily")
    p.add_argument("--limit-videos", type=int, help="Only the N most recent videos (testing)")
    p.add_argument("--video-ids", help="Comma-separated video IDs: load reports only for these "
                                       "(e.g. backfill videos recovered from playlists)")
    return p.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    cfg = load_config()
    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ") + "-" + uuid.uuid4().hex[:6]
    end = date.today() - timedelta(days=cfg.data_lag_days)  # YouTube data lags ~2-3 days

    creds = get_credentials(cfg)
    youtube = build_service("youtube", "v3", creds)
    analytics = build_service("youtubeAnalytics", "v2", creds)
    wh = Warehouse(bigquery.Client(project=cfg.gcp_project_id,
                                   credentials=get_bigquery_credentials(cfg, creds)),
                   cfg.bq_dataset_raw, cfg.bq_location)
    wh.ensure_dataset()

    # ---- 1. Video list from two sources, then video metadata (always refreshed) ----
    channel = get_my_channel(youtube)
    print(f"Channel: {channel['snippet']['title']} ({channel['id']})")

    # Source 1: the channel's upload list (YouTube silently leaves some videos out)
    upload_ids = list_upload_ids(youtube, channel["contentDetails"]["relatedPlaylists"]["uploads"])
    print(f"Upload list: {len(upload_ids)} videos")

    # Source 2: our own playlists (read before the metadata so they can fill the gaps)
    playlist_rows = None
    try:
        playlist_rows = get_playlist_items(youtube, run_id)
    except Exception as exc:  # playlists are nice-to-have; never block the main reports
        print(f"Playlists skipped: {type(exc).__name__}: {str(exc)[:300]}")

    if playlist_rows:
        known = set(upload_ids)
        candidates = [r["video_id"] for r in playlist_rows if r["video_id"] not in known]
        recovered = find_own_videos(youtube, candidates, channel["id"])
        print(f"Recovered {len(recovered)} own videos missing from the upload list"
              + (f": {', '.join(recovered)}" if recovered else ""))
        upload_ids = upload_ids + recovered

    # Source 3: every video stored before or with daily history (the list never forgets).
    # Dec 2026: merging two playlists made 25 unlisted videos drop out of both lists.
    # Every known ID is re-checked; only YouTube's answer decides whether it still exists.
    stored = wh.stored_videos()
    known_ids = set(stored) | wh.history_video_ids()
    missing_known = sorted(known_ids - set(upload_ids))
    kept = find_own_videos(youtube, missing_known, channel["id"])
    if kept:
        print(f"Kept {len(kept)} known videos missing from both lists: {', '.join(kept)}")
    upload_ids = upload_ids + kept

    videos = get_video_metadata(youtube, upload_ids, run_id)  # live videos only

    # Videos YouTube no longer returns are deleted: keep them with their last known
    # metadata, so their past views and revenue stay in every total (history is never rewritten).
    live_ids = {v["video_id"] for v in videos}
    deleted, no_metadata = [], []
    for vid in sorted(known_ids - live_ids):
        if vid in stored:
            row = dict(stored[vid])
            row["privacy_status"] = "deleted"
            row["_run_id"] = run_id
            deleted.append(row)
        else:
            no_metadata.append(vid)
    # Guard: a glitch (API error, empty answer) must not mark many videos as deleted at once.
    # Real deletions come a few at a time; above the limit the run stops before writing.
    newly_deleted = [r["video_id"] for r in deleted if stored[r["video_id"]].get("privacy_status") != "deleted"]
    limit = int(os.getenv("MAX_NEW_DELETED", "5"))
    if len(newly_deleted) > limit:
        print(f"  ! {len(newly_deleted)} videos would be marked deleted in one run (limit {limit}): "
              f"{', '.join(newly_deleted)}. Nothing written. If these deletions are real, "
              f"rerun with MAX_NEW_DELETED={len(newly_deleted)}.")
        return 1
    if newly_deleted:
        print(f"Newly deleted videos (kept with their history): {', '.join(newly_deleted)}")

    if no_metadata:
        print(f"  ! {len(no_metadata)} videos have history but no stored metadata "
              f"(dbt tests will flag them): {', '.join(no_metadata)}")

    wh.replace_videos(videos + deleted)
    print(f"Loaded metadata for {len(videos)} live videos + {len(deleted)} deleted "
          f"-> {cfg.bq_dataset_raw}.videos")

    if playlist_rows:
        wh.replace_playlist_items(playlist_rows)
        print(f"Loaded {len(playlist_rows)} playlist entries -> "
              f"{cfg.bq_dataset_raw}.playlist_items")
    if args.mode == "metadata":
        print("Done (metadata only).")
        return 0

    videos.sort(key=lambda v: v["published_at"] or "", reverse=True)
    if args.limit_videos:
        videos = videos[: args.limit_videos]
    if args.video_ids:
        wanted = {v.strip() for v in args.video_ids.split(",") if v.strip()}
        videos = [v for v in videos if v["video_id"] in wanted]
        missing = wanted - {v["video_id"] for v in videos}
        print(f"Only these videos: {len(videos)} of {len(wanted)} requested"
              + (f" (not on the channel: {', '.join(sorted(missing))})" if missing else ""))
    published = {v["video_id"]: date.fromisoformat(v["published_at"][:10]) for v in videos}

    # ---- 2. Decide which reports and which date windows ----
    selected = _select_reports(args)
    if args.mode == "backfill":
        daily_start = cfg.channel_start_date
        window = (cfg.channel_start_date, end)
    elif args.mode == "daily":
        daily_start = end - timedelta(days=args.days - 1)
        window = None
    else:  # monthly
        first_this_month = date.today().replace(day=1)
        last_month_end = first_this_month - timedelta(days=1)
        window = (last_month_end.replace(day=1), last_month_end)
        daily_start = None

    ok = True
    if args.mode == "yearly":
        # One window per calendar year, channel-level window reports only (cheap: 1 query per year)
        for report in selected:
            if report.granularity != "window" or report.scope != "channel":
                continue
            for y in range(cfg.channel_start_date.year, end.year + 1):
                ys, ye = max(cfg.channel_start_date, date(y, 1, 1)), min(end, date(y, 12, 31))
                ok &= _run_one(report, args, analytics, wh, published, ys, ye, run_id, cfg)
        print("Done." if ok else "Done with warnings.")
        return 0 if ok else 1

    for report in selected:
        if report.granularity == "daily" and daily_start is None:
            continue
        if report.granularity == "window" and window is None:
            continue
        start, stop = (daily_start, end) if report.granularity == "daily" else window
        ok &= _run_one(report, args, analytics, wh, published, start, stop, run_id, cfg)

    print("Done." if ok else "Done with warnings (see messages above and the _load_log table).")
    return 0 if ok else 1


def _select_reports(args) -> list[Report]:
    if not args.reports:
        return REPORTS
    names = [n.strip() for n in args.reports.split(",") if n.strip()]
    unknown = [n for n in names if n not in REPORTS_BY_NAME]
    if unknown:
        raise SystemExit(f"Unknown report(s): {unknown}. Valid: {list(REPORTS_BY_NAME)}")
    return [REPORTS_BY_NAME[n] for n in names]


def _run_one(report, args, analytics, wh, published, start, stop, run_id, cfg) -> bool:
    stats = {"rows": 0, "fallback": 0, "failed": 0}
    status, message = "success", ""
    print(f"\n[{report.name}] {start} -> {stop}")
    try:
        if report.scope == "channel":
            rows, used = run_report(analytics, report, start, stop)
            stats["fallback"] += used != report.metrics
            if report.granularity == "window":
                for r in rows:
                    r["period_start"] = start.isoformat()
                    r["period_end"] = stop.isoformat()
                stats["rows"] += wh.replace_window_slice(
                    report, _stamp(rows, run_id), start, stop, None)
            else:
                stats["rows"] += wh.replace_daily_slice(
                    report, _stamp(rows, run_id), start, stop, None)
        else:
            ids = [vid for vid, pub in published.items() if pub <= stop]
            for i in range(0, len(ids), cfg.video_batch_size):
                batch = ids[i : i + cfg.video_batch_size]
                batch_rows: list[dict[str, Any]] = []
                for vid in batch:
                    q_start = max(start, published[vid])  # no data before publish date
                    try:
                        rows, used = run_report(analytics, report, q_start, stop, vid)
                    except ReportUnavailable as exc:
                        stats["failed"] += 1
                        if report.optional:
                            raise  # skip the whole optional report on first failure
                        print(f"  ! {vid}: {exc}")
                        continue
                    stats["fallback"] += used != report.metrics
                    for r in rows:
                        r["video_id"] = vid
                        if report.granularity == "window":
                            r["period_start"] = start.isoformat()
                            r["period_end"] = stop.isoformat()
                    batch_rows += rows
                stamped = _stamp(batch_rows, run_id)
                if report.granularity == "daily":
                    stats["rows"] += wh.replace_daily_slice(report, stamped, start, stop, batch)
                else:
                    stats["rows"] += wh.replace_window_slice(report, stamped, start, stop, batch)
                print(f"  batch {i // cfg.video_batch_size + 1}: {len(batch)} videos, "
                      f"{len(batch_rows)} rows")
        if stats["failed"]:
            status, message = "partial", f"{stats['failed']} video queries failed"
    except ReportUnavailable as exc:
        status = "skipped" if report.optional else "failed"
        message = str(exc)
        print(f"  {'Skipped optional report' if report.optional else 'FAILED'}: {exc}")
    except Exception as exc:  # keep going with other reports, but record the failure
        status, message = "failed", f"{type(exc).__name__}: {exc}"[:1000]
        print(f"  FAILED: {message}")

    if stats["fallback"]:
        print(f"  note: {stats['fallback']} queries used the fallback metric list")
    print(f"  -> {stats['rows']} rows, status={status}")
    wh.log_run({
        "run_id": run_id, "mode": args.mode, "report": report.name,
        "start_date": start.isoformat(), "end_date": stop.isoformat(),
        "videos_requested": len(published) if report.scope == "video" else None,
        "rows_loaded": stats["rows"], "queries_fallback": stats["fallback"],
        "queries_failed": stats["failed"], "status": status, "message": message,
        "finished_at": datetime.now(timezone.utc).isoformat(),
    })
    return status in ("success", "skipped")


def _stamp(rows: list[dict[str, Any]], run_id: str) -> list[dict[str, Any]]:
    now = datetime.now(timezone.utc).isoformat()
    for r in rows:
        r["_loaded_at"] = now
        r["_run_id"] = run_id
    return rows


if __name__ == "__main__":
    sys.exit(main())
