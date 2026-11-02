"""Load hand-made files from manual_data/ into BigQuery dataset `manual_data`.

  python -m gamagazine_bi.load_manual

Loads (each run fully replaces the table, so re-running is safe):
  1. manual_data/playlist_game_map.csv          -> manual_data.playlist_game_map
  2. manual_data/geo_exports/geo_*.csv            -> manual_data.geo_playlist_country
     (YouTube Studio > playlist > Geography tab, Lifetime, exported as CSV)
  3. manual_data/external/vidiq_scores.csv        -> external_vidiq.video_scores
     (third-party ESTIMATES from vidIQ: title & thumbnail scores; never mix with YouTube actuals)

In Phase 3 dbt "seeds" will take over this job; until then this script does it.
"""
from __future__ import annotations

import csv
import re
from datetime import datetime, timezone
from pathlib import Path

from google.cloud import bigquery

from .auth import get_bigquery_credentials
from .config import PROJECT_ROOT, load_config

DATASET = "manual_data"

# File name (without "geo_" and ".csv", lower-case, spaces/underscores ignored) -> game name.
# Game names must match the `game` column in playlist_game_map.csv.
GEO_FILE_GAME = {
    "battlefield1": "Battlefield 1",
    "blessunleashed": "Bless Unleashed",
    "codevein": "Code Vein",
    "codeveindlcs": "Code Vein DLC",
    "destiny2": "Destiny 2",
    "gearsofwar": "Gears of War E-Day",
    "genshinimpact": "Genshin Impact",
    "halo": "Halo",
    "ittakestwo": "It Takes Two",
    "mortalshell2": "Mortal Shell 2",
    "operationtango": "Operation Tango",
    "plaguetale": "A Plague Tale: Resonance",
    "rdr2chapter2": "RDR2",
    "rdr2chapter3": "RDR2",
    "spellbreak": "Spellbreak",
    "thefirstdescendant": "The First Descendant",
    "valormortis": "Valor Mortis",
}

# Studio column headers we accept (English UI; add variants here if needed)
COLS = {
    "country": ["geography", "country"],
    "views": ["views"],
    "engaged_views": ["engaged views"],
    "watch_hours": ["watch time (hours)"],
    "revenue_eur": ["estimated revenue (eur)", "your estimated revenue (eur)"],
}

GEO_SCHEMA = [
    bigquery.SchemaField("game", "STRING"),
    bigquery.SchemaField("source_file", "STRING"),
    bigquery.SchemaField("country", "STRING"),
    bigquery.SchemaField("is_total_row", "BOOL"),
    bigquery.SchemaField("views", "INT64"),
    bigquery.SchemaField("engaged_views", "INT64"),
    bigquery.SchemaField("watch_hours", "FLOAT64"),
    bigquery.SchemaField("revenue_eur", "FLOAT64"),
    bigquery.SchemaField("_loaded_at", "TIMESTAMP"),
]


VIDIQ_SCHEMA = [
    bigquery.SchemaField("video_id", "STRING"),
    bigquery.SchemaField("video_type", "STRING"),
    bigquery.SchemaField("title_score", "FLOAT64"),
    bigquery.SchemaField("thumbnail_score", "FLOAT64"),
    bigquery.SchemaField("thumb_strengths", "STRING"),
    bigquery.SchemaField("thumb_improvements", "STRING"),
    bigquery.SchemaField("error", "STRING"),
    bigquery.SchemaField("scored_at", "DATE"),
]


def _key(name: str) -> str:
    return re.sub(r"[^a-z0-9]", "", name.lower())


def _num(value: str | None, as_int: bool):
    if value is None or value.strip() == "":
        return None
    v = float(value.replace(",", ""))
    return int(round(v)) if as_int else v


def read_geo_files(folder: Path) -> list[dict]:
    rows, loaded_at = [], datetime.now(timezone.utc).isoformat()
    files = sorted(folder.glob("geo_*.csv"))
    if not files:
        raise SystemExit(f"No geo_*.csv files found in {folder}")
    for f in files:
        key = _key(f.stem[len("geo_"):])
        game = GEO_FILE_GAME.get(key)
        if game is None:
            raise SystemExit(f"Unknown file {f.name}: add '{key}' to GEO_FILE_GAME in load_manual.py")
        with f.open(encoding="utf-8-sig", newline="") as fh:
            sample = fh.read(2048)
            fh.seek(0)
            delim = ";" if sample.count(";") > sample.count(",") else ","
            reader = csv.DictReader(fh, delimiter=delim)
            header = {_key(h): h for h in reader.fieldnames or []}
            col = {}
            for target, options in COLS.items():
                found = next((header[_key(o)] for o in options if _key(o) in header), None)
                col[target] = found
            if not col["country"] or not col["views"]:
                raise SystemExit(f"{f.name}: expected columns Geography and Views, got {reader.fieldnames}")
            n = 0
            for r in reader:
                country = (r[col["country"]] or "").strip()
                if not country:
                    continue
                rows.append({
                    "game": game,
                    "source_file": f.name,
                    "country": country,
                    "is_total_row": country.lower() == "total",
                    "views": _num(r.get(col["views"]), True),
                    "engaged_views": _num(r.get(col["engaged_views"]), True) if col["engaged_views"] else None,
                    "watch_hours": _num(r.get(col["watch_hours"]), False) if col["watch_hours"] else None,
                    "revenue_eur": _num(r.get(col["revenue_eur"]), False) if col["revenue_eur"] else None,
                    "_loaded_at": loaded_at,
                })
                n += 1
            missing = [k for k, v in col.items() if v is None]
            note = f" (missing columns: {', '.join(missing)})" if missing else ""
            print(f"  {f.name:40} -> {game:28} {n:4} rows{note}")
    return rows


def main() -> None:
    cfg = load_config()
    client = bigquery.Client(project=cfg.gcp_project_id,
                             credentials=get_bigquery_credentials(cfg, None))
    ds = bigquery.Dataset(f"{client.project}.{DATASET}")
    ds.location = cfg.bq_location
    client.create_dataset(ds, exists_ok=True)
    md = PROJECT_ROOT / "manual_data"

    # 1. playlist map (schema auto-detected, like the console upload)
    pm = md / "playlist_game_map.csv"
    if pm.exists():
        job = client.load_table_from_file(
            pm.open("rb"), f"{client.project}.{DATASET}.playlist_game_map",
            job_config=bigquery.LoadJobConfig(
                source_format=bigquery.SourceFormat.CSV, skip_leading_rows=1, autodetect=True,
                write_disposition=bigquery.WriteDisposition.WRITE_TRUNCATE))
        job.result()
        print(f"playlist_game_map: {job.output_rows} rows")

    # 2. geo exports
    print("Geo exports:")
    rows = read_geo_files(md / "geo_exports")
    job = client.load_table_from_json(
        rows, f"{client.project}.{DATASET}.geo_playlist_country",
        job_config=bigquery.LoadJobConfig(
            schema=GEO_SCHEMA, write_disposition=bigquery.WriteDisposition.WRITE_TRUNCATE))
    job.result()
    print(f"geo_playlist_country: {len(rows)} rows loaded")

    # 3. vidIQ scores (external, third-party estimates) -> separate dataset
    vs = md / "external" / "vidiq_scores.csv"
    if vs.exists():
        ext = bigquery.Dataset(f"{client.project}.external_vidiq")
        ext.location = cfg.bq_location
        ext.description = "Third-party estimates from vidIQ. Not YouTube actuals."
        client.create_dataset(ext, exists_ok=True)
        job = client.load_table_from_file(
            vs.open("rb"), f"{client.project}.external_vidiq.video_scores",
            job_config=bigquery.LoadJobConfig(
                source_format=bigquery.SourceFormat.CSV, skip_leading_rows=1,
                schema=VIDIQ_SCHEMA,
                write_disposition=bigquery.WriteDisposition.WRITE_TRUNCATE))
        job.result()
        print(f"external_vidiq.video_scores: {job.output_rows} rows")

    # 4. vidIQ market research (keywords, competitor videos, rising keywords) -> auto-detected schemas
    for f in sorted((md / "external" / "market").glob("*.csv")):
        job = client.load_table_from_file(
            f.open("rb"), f"{client.project}.external_vidiq.market_{f.stem}",
            job_config=bigquery.LoadJobConfig(
                source_format=bigquery.SourceFormat.CSV, skip_leading_rows=1, autodetect=True,
                allow_quoted_newlines=True,
                write_disposition=bigquery.WriteDisposition.WRITE_TRUNCATE))
        job.result()
        print(f"external_vidiq.market_{f.stem}: {job.output_rows} rows")


if __name__ == "__main__":
    main()
