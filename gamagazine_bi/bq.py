"""BigQuery helpers: dataset, explicit table schemas, idempotent loads.

Idempotent = running the same load twice never creates duplicates:
we DELETE the slice we are about to write (same days / period and same videos),
then append the fresh rows. That lets us safely re-pull the last N days every
morning, because YouTube revises recent numbers for a few days.
"""
from __future__ import annotations

from datetime import date
from typing import Any

from google.cloud import bigquery
from google.cloud.exceptions import NotFound

from .analytics_reports import INTEGER_METRICS, Report

_DIM_TYPES = {
    "day": "DATE",
    "country": "STRING",
    "ageGroup": "STRING",
    "gender": "STRING",
    "insightTrafficSourceType": "STRING",
    "insightTrafficSourceDetail": "STRING",
}

VIDEOS_SCHEMA = [
    bigquery.SchemaField("video_id", "STRING", mode="REQUIRED"),
    bigquery.SchemaField("title", "STRING"),
    bigquery.SchemaField("description", "STRING"),
    bigquery.SchemaField("published_at", "TIMESTAMP"),
    bigquery.SchemaField("tags", "STRING", mode="REPEATED"),
    bigquery.SchemaField("category_id", "STRING"),
    bigquery.SchemaField("default_audio_language", "STRING"),
    bigquery.SchemaField("live_broadcast_content", "STRING"),
    bigquery.SchemaField("thumbnail_url", "STRING"),
    bigquery.SchemaField("duration_iso", "STRING"),
    bigquery.SchemaField("duration_seconds", "INT64"),
    bigquery.SchemaField("definition", "STRING"),
    bigquery.SchemaField("caption", "STRING"),
    bigquery.SchemaField("privacy_status", "STRING"),
    bigquery.SchemaField("made_for_kids", "BOOL"),
    bigquery.SchemaField("view_count_snapshot", "INT64"),
    bigquery.SchemaField("like_count_snapshot", "INT64"),
    bigquery.SchemaField("comment_count_snapshot", "INT64"),
    bigquery.SchemaField("_loaded_at", "TIMESTAMP"),
    bigquery.SchemaField("_run_id", "STRING"),
]

PLAYLIST_ITEMS_SCHEMA = [
    bigquery.SchemaField("playlist_id", "STRING", mode="REQUIRED"),
    bigquery.SchemaField("playlist_title", "STRING"),
    bigquery.SchemaField("playlist_privacy", "STRING"),
    bigquery.SchemaField("playlist_item_count", "INT64"),
    bigquery.SchemaField("video_id", "STRING", mode="REQUIRED"),
    bigquery.SchemaField("position", "INT64"),
    bigquery.SchemaField("added_at", "TIMESTAMP"),
    bigquery.SchemaField("_loaded_at", "TIMESTAMP"),
    bigquery.SchemaField("_run_id", "STRING"),
]

LOAD_LOG_SCHEMA = [
    bigquery.SchemaField("run_id", "STRING"),
    bigquery.SchemaField("mode", "STRING"),
    bigquery.SchemaField("report", "STRING"),
    bigquery.SchemaField("start_date", "DATE"),
    bigquery.SchemaField("end_date", "DATE"),
    bigquery.SchemaField("videos_requested", "INT64"),
    bigquery.SchemaField("rows_loaded", "INT64"),
    bigquery.SchemaField("queries_fallback", "INT64"),
    bigquery.SchemaField("queries_failed", "INT64"),
    bigquery.SchemaField("status", "STRING"),
    bigquery.SchemaField("message", "STRING"),
    bigquery.SchemaField("finished_at", "TIMESTAMP"),
]


def report_schema(report: Report) -> list[bigquery.SchemaField]:
    fields = []
    if report.scope == "video":
        fields.append(bigquery.SchemaField("video_id", "STRING", mode="REQUIRED"))
    for d in report.dimensions:
        fields.append(bigquery.SchemaField(d, _DIM_TYPES.get(d, "STRING")))
    for m in report.metrics:
        fields.append(bigquery.SchemaField(m, "INT64" if m in INTEGER_METRICS else "FLOAT64"))
    if report.granularity == "window":
        fields += [
            bigquery.SchemaField("period_start", "DATE", mode="REQUIRED"),
            bigquery.SchemaField("period_end", "DATE", mode="REQUIRED"),
        ]
    fields += [
        bigquery.SchemaField("_loaded_at", "TIMESTAMP"),
        bigquery.SchemaField("_run_id", "STRING"),
    ]
    return fields


def _json_safe(value: Any) -> Any:
    """BigQuery returns dates/timestamps as Python objects; JSON loads need text."""
    return value.isoformat() if hasattr(value, "isoformat") else value


class Warehouse:
    def __init__(self, client: bigquery.Client, dataset: str, location: str):
        self.client = client
        self.dataset_id = f"{client.project}.{dataset}"
        self.location = location

    # ---------- setup ----------
    def ensure_dataset(self) -> None:
        try:
            ds = self.client.get_dataset(self.dataset_id)
            if ds.location.upper() != self.location.upper():
                raise SystemExit(
                    f"Dataset {self.dataset_id} exists in {ds.location}, but .env says "
                    f"{self.location}. Keep everything in one location."
                )
        except NotFound:
            ds = bigquery.Dataset(self.dataset_id)
            ds.location = self.location
            ds.description = "Raw YouTube data for the Gamagazine BI project (bronze layer)."
            self.client.create_dataset(ds)
            print(f"Created dataset {self.dataset_id} in {self.location}")

    def ensure_table(self, name: str, schema: list[bigquery.SchemaField],
                     partition_field: str | None = None, cluster: list[str] | None = None,
                     description: str = "") -> str:
        table_id = f"{self.dataset_id}.{name}"
        try:
            self.client.get_table(table_id)
        except NotFound:
            table = bigquery.Table(table_id, schema=schema)
            if partition_field:
                table.time_partitioning = bigquery.TimePartitioning(
                    type_=bigquery.TimePartitioningType.MONTH, field=partition_field
                )
            if cluster:
                table.clustering_fields = cluster
            table.description = description
            self.client.create_table(table)
            print(f"Created table {table_id}")
        return table_id

    def ensure_report_table(self, report: Report) -> str:
        partition = "day" if "day" in report.dimensions else None
        cluster = ["video_id"] if report.scope == "video" else None
        return self.ensure_table(report.name, report_schema(report), partition, cluster,
                                 report.description)

    # ---------- loads ----------
    def replace_daily_slice(self, report: Report, rows: list[dict[str, Any]],
                            start: date, end: date, video_ids: list[str] | None) -> int:
        table_id = self.ensure_report_table(report)
        sql = f"DELETE FROM `{table_id}` WHERE day BETWEEN @start AND @end"
        params = [
            bigquery.ScalarQueryParameter("start", "DATE", start),
            bigquery.ScalarQueryParameter("end", "DATE", end),
        ]
        if video_ids is not None:
            sql += " AND video_id IN UNNEST(@ids)"
            params.append(bigquery.ArrayQueryParameter("ids", "STRING", video_ids))
        self._run(sql, params)
        return self._append(table_id, report_schema(report), rows)

    def replace_window_slice(self, report: Report, rows: list[dict[str, Any]],
                             period_start: date, period_end: date,
                             video_ids: list[str] | None) -> int:
        table_id = self.ensure_report_table(report)
        sql = f"DELETE FROM `{table_id}` WHERE period_start = @ps AND period_end = @pe"
        params = [
            bigquery.ScalarQueryParameter("ps", "DATE", period_start),
            bigquery.ScalarQueryParameter("pe", "DATE", period_end),
        ]
        if video_ids is not None:
            sql += " AND video_id IN UNNEST(@ids)"
            params.append(bigquery.ArrayQueryParameter("ids", "STRING", video_ids))
        self._run(sql, params)
        return self._append(table_id, report_schema(report), rows)

    def stored_videos(self) -> dict[str, dict[str, Any]]:
        """The video rows the last run stored, by video_id ({} on the very first run).

        Used so that the video list never forgets a video: deleted videos keep their
        last known metadata (title, publish date, duration) next to their history.
        """
        try:
            rows = self.client.query(f"SELECT * FROM `{self.dataset_id}.videos`",
                                     location=self.location).result()
        except NotFound:
            return {}
        return {r["video_id"]: {k: _json_safe(v) for k, v in r.items()} for r in rows}

    def history_video_ids(self) -> set[str]:
        """Every video ID that has daily history (views, revenue or traffic rows)."""
        ids: set[str] = set()
        for table in ("video_daily", "video_revenue_daily", "video_traffic_source_daily"):
            try:
                rows = self.client.query(
                    f"SELECT DISTINCT video_id FROM `{self.dataset_id}.{table}`",
                    location=self.location).result()
            except NotFound:
                continue
            ids.update(r["video_id"] for r in rows)
        return ids

    def replace_videos(self, rows: list[dict[str, Any]]) -> int:
        return self._truncate_load("videos", VIDEOS_SCHEMA, rows,
                                   "Every video ever seen: latest metadata; deleted videos keep their last known metadata (privacy_status = deleted).")

    def replace_playlist_items(self, rows: list[dict[str, Any]]) -> int:
        return self._truncate_load("playlist_items", PLAYLIST_ITEMS_SCHEMA, rows,
                                   "Which video sits in which playlist (latest snapshot).")

    def _truncate_load(self, name, schema, rows, description) -> int:
        table_id = self.ensure_table(name, schema, description=description)
        job = self.client.load_table_from_json(
            rows, table_id,
            job_config=bigquery.LoadJobConfig(
                schema=schema,
                write_disposition=bigquery.WriteDisposition.WRITE_TRUNCATE,
            ),
        )
        job.result()
        return len(rows)

    def log_run(self, entry: dict[str, Any]) -> None:
        table_id = self.ensure_table("_load_log", LOAD_LOG_SCHEMA,
                                     description="One row per report per run (audit trail).")
        self._append(table_id, LOAD_LOG_SCHEMA, [entry])

    # ---------- internals ----------
    def _append(self, table_id: str, schema, rows: list[dict[str, Any]]) -> int:
        if not rows:
            return 0
        job = self.client.load_table_from_json(
            rows, table_id,
            job_config=bigquery.LoadJobConfig(
                schema=schema,
                write_disposition=bigquery.WriteDisposition.WRITE_APPEND,
                ignore_unknown_values=True,
            ),
        )
        job.result()
        return len(rows)

    def _run(self, sql: str, params) -> None:
        cfg = bigquery.QueryJobConfig(query_parameters=params)
        self.client.query(sql, job_config=cfg, location=self.location).result()
