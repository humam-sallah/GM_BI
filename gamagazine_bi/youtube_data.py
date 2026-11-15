"""YouTube Data API v3: channel info and metadata for every uploaded video."""
from __future__ import annotations

import re
from datetime import datetime, timezone
from typing import Any

from googleapiclient.errors import HttpError

_DURATION_RE = re.compile(
    r"P(?:(?P<d>\d+)D)?(?:T(?:(?P<h>\d+)H)?(?:(?P<m>\d+)M)?(?:(?P<s>\d+)S)?)?"
)


def iso_duration_to_seconds(value: str | None) -> int | None:
    """'PT31M5S' -> 1865. Returns None for missing/unparseable values."""
    if not value:
        return None
    m = _DURATION_RE.fullmatch(value)
    if not m:
        return None
    parts = {k: int(v) if v else 0 for k, v in m.groupdict().items()}
    return parts["d"] * 86400 + parts["h"] * 3600 + parts["m"] * 60 + parts["s"]


def get_my_channel(youtube) -> dict[str, Any]:
    resp = youtube.channels().list(
        part="snippet,contentDetails,statistics", mine=True
    ).execute(num_retries=5)
    items = resp.get("items", [])
    if not items:
        raise SystemExit(
            "No channel found for this Google account. If Gamagazine is a Brand Account, "
            "delete secrets/token.json and log in again, choosing the Gamagazine channel."
        )
    return items[0]


def list_upload_ids(youtube, uploads_playlist_id: str) -> list[str]:
    """All upload IDs, each exactly once (YouTube paging can repeat items/pages)."""
    ids: list[str] = []
    seen: set[str] = set()
    seen_tokens: set[str] = set()
    page_token = None
    while True:
        resp = youtube.playlistItems().list(
            part="contentDetails",
            playlistId=uploads_playlist_id,
            maxResults=50,
            pageToken=page_token,
        ).execute(num_retries=5)
        for it in resp.get("items", []):
            vid = it["contentDetails"]["videoId"]
            if vid not in seen:  # de-duplicate
                seen.add(vid)
                ids.append(vid)
        page_token = resp.get("nextPageToken")
        if not page_token:
            return ids
        if page_token in seen_tokens:  # loop guard
            print(f"  ! Upload list paging repeated itself; stopped with {len(ids)} videos")
            return ids
        seen_tokens.add(page_token)


def find_own_videos(youtube, candidate_ids: list[str], channel_id: str) -> list[str]:
    """Which of these video IDs belong to our channel?

    Used as a second source for the video list: YouTube's upload list silently leaves
    some videos out (Session 19: 5 public videos missing). Our own playlists contain them,
    mixed with other creators' videos, so we keep only IDs whose channel is ours.
    Deleted or private-to-others videos simply don't come back from the API.
    """
    own: list[str] = []
    unique_ids = list(dict.fromkeys(candidate_ids))  # de-duplicate, keep order
    for i in range(0, len(unique_ids), 50):          # the API accepts 50 IDs per request
        resp = youtube.videos().list(
            part="snippet", id=",".join(unique_ids[i : i + 50]), maxResults=50,
        ).execute(num_retries=5)
        for v in resp.get("items", []):
            if v.get("snippet", {}).get("channelId") == channel_id:
                own.append(v["id"])
    return own


def get_video_metadata(youtube, video_ids: list[str], run_id: str) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    loaded_at = datetime.now(timezone.utc).isoformat()
    for i in range(0, len(video_ids), 50):
        resp = youtube.videos().list(
            part="snippet,contentDetails,statistics,status",
            id=",".join(video_ids[i : i + 50]),
            maxResults=50,
        ).execute(num_retries=5)
        for v in resp.get("items", []):
            if any(r["video_id"] == v["id"] for r in rows):
                continue  # never write the same video twice
            sn, cd = v.get("snippet", {}), v.get("contentDetails", {})
            st, stat = v.get("status", {}), v.get("statistics", {})
            rows.append(
                {
                    "video_id": v["id"],
                    "title": sn.get("title"),
                    "description": sn.get("description"),
                    "published_at": sn.get("publishedAt"),
                    "tags": sn.get("tags", []),
                    "category_id": sn.get("categoryId"),
                    "default_audio_language": sn.get("defaultAudioLanguage"),
                    "live_broadcast_content": sn.get("liveBroadcastContent"),
                    "thumbnail_url": (sn.get("thumbnails", {}).get("high") or {}).get("url"),
                    "duration_iso": cd.get("duration"),
                    "duration_seconds": iso_duration_to_seconds(cd.get("duration")),
                    "definition": cd.get("definition"),
                    "caption": cd.get("caption"),
                    "privacy_status": st.get("privacyStatus"),
                    "made_for_kids": st.get("madeForKids"),
                    "view_count_snapshot": _int(stat.get("viewCount")),
                    "like_count_snapshot": _int(stat.get("likeCount")),
                    "comment_count_snapshot": _int(stat.get("commentCount")),
                    "_loaded_at": loaded_at,
                    "_run_id": run_id,
                }
            )
    return rows


def get_playlist_items(youtube, run_id: str) -> list[dict[str, Any]]:
    """Every (playlist, video) pair from the channel's own playlists, incl. private ones."""
    loaded_at = datetime.now(timezone.utc).isoformat()
    playlists: list[dict[str, Any]] = []
    page_token = None
    while True:
        resp = youtube.playlists().list(
            part="snippet,status,contentDetails", mine=True, maxResults=50,
            pageToken=page_token,
        ).execute(num_retries=5)
        playlists += resp.get("items", [])
        page_token = resp.get("nextPageToken")
        if not page_token:
            break

    print(f"Found {len(playlists)} playlists, reading their videos...", flush=True)
    rows: list[dict[str, Any]] = []
    for n, pl in enumerate(playlists, start=1):
        print(f"  {n}/{len(playlists)} {pl['snippet'].get('title', '')[:60]}", flush=True)
        expected = pl.get("contentDetails", {}).get("itemCount") or 0
        max_pages = expected // 50 + 2      # guard 2: never read more pages than needed
        seen_tokens: set[str] = set()       # guard 1: stop if YouTube repeats a page token
        seen_videos: set[str] = set()
        got, pages = 0, 0
        page_token = None
        while True:
            pages += 1
            try:
                resp = youtube.playlistItems().list(
                    part="snippet,contentDetails", playlistId=pl["id"], maxResults=50,
                    pageToken=page_token,
                ).execute(num_retries=5)
            except HttpError as exc:
                status = getattr(exc.resp, "status", None)
                if status == 404:
                    # Known YouTube quirk: a later page of some playlists returns 404.
                    print(f"     ! YouTube refused a page after {got} of {expected} items; "
                          "keeping partial list", flush=True)
                    break
                if status == 403 and "quota" in str(exc).lower():
                    # guard 3: daily quota used up -> keep what we have, stop cleanly
                    print("     ! Daily YouTube Data API quota exhausted; keeping playlists "
                          "loaded so far. Run again after the quota resets "
                          "(midnight Pacific time, ~09:00 Berlin).", flush=True)
                    return rows
                raise
            for it in resp.get("items", []):
                vid = it["contentDetails"]["videoId"]
                if vid in seen_videos:
                    continue
                seen_videos.add(vid)
                got += 1
                rows.append({
                    "playlist_id": pl["id"],
                    "playlist_title": pl["snippet"].get("title"),
                    "playlist_privacy": pl.get("status", {}).get("privacyStatus"),
                    "playlist_item_count": expected,
                    "video_id": it["contentDetails"]["videoId"],
                    "position": it["snippet"].get("position"),
                    "added_at": it["snippet"].get("publishedAt"),
                    "_loaded_at": loaded_at,
                    "_run_id": run_id,
                })
            page_token = resp.get("nextPageToken")
            if not page_token:
                break
            if page_token in seen_tokens or pages >= max_pages:
                print(f"     ! YouTube kept returning more pages (loop); stopped after "
                      f"{got} of {expected} items", flush=True)
                break
            seen_tokens.add(page_token)
    return rows


def _int(value: Any) -> int | None:
    return int(value) if value is not None else None
