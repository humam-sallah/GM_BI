"""Load hand-made files from manual_data/ into BigQuery dataset `manual_data`.

  python -m gamagazine_bi.load_manual

Loads (each run fully replaces the table, so re-running is safe):
  1. manual_data/playlist_game_map.csv          -> manual_data.playlist_game_map
  2. manual_data/geo_exports/geo_*.csv            -> manual_data.geo_playlist_country
     (YouTube Studio > playlist > Geography tab, Lifetime, exported as CSV)
  3. manual_data/external/vidiq_scores.csv        -> external_vidiq.video_scores
     (third-party ESTIMATES from vidIQ: title & thumbnail scores; never mix with YouTube actuals)
  4. manual_data/game_metadata.csv                -> manual_data.game_metadata
     (one row per game: release date, price model, platforms...; dates like 9/28/2020 or 2020-09-28)
  5. manual_data/<game> versions release dates.csv -> manual_data.video_version
     (one row per video: release date of the game version/expansion it covers;
      every file matching '* versions release dates.csv' is loaded, e.g. Genshin, Destiny)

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


GAME_META_SCHEMA = [
    bigquery.SchemaField("game", "STRING"),
    bigquery.SchemaField("franchise", "STRING"),
    bigquery.SchemaField("release_date", "DATE"),
    bigquery.SchemaField("price_model", "STRING"),
    bigquery.SchemaField("art_style", "STRING"),
    bigquery.SchemaField("live_service", "BOOL"),
    bigquery.SchemaField("nostalgia_ip", "BOOL"),
    bigquery.SchemaField("platforms", "STRING"),
    bigquery.SchemaField("notes", "STRING"),
]

VIDEO_VERSION_SCHEMA = [
    bigquery.SchemaField("video_id", "STRING"),
    bigquery.SchemaField("version_release_date", "DATE"),
    bigquery.SchemaField("source_file", "STRING"),
]


def _date(value: str | None) -> str | None:
    """Accept 9/28/2020, 2020-09-28, 28.09.2020 or 28-Sep-20; return ISO text or None."""
    if value is None or value.strip() == "":
        return None
    for fmt in ("%m/%d/%Y", "%Y-%m-%d", "%d.%m.%Y", "%d-%b-%y"):
        try:
            return datetime.strptime(value.strip(), fmt).date().isoformat()
        except ValueError:
            pass
    raise SystemExit(f"Unreadable date: {value!r}")


def _bool(value: str | None) -> bool | None:
    v = (value or "").strip().lower()
    return True if v == "true" else False if v == "false" else None


def _read_csv(path: Path) -> list[dict]:
    """Read a CSV saved by Excel (comma or semicolon, optional BOM); drop empty columns."""
    text = path.read_text(encoding="utf-8-sig")
    delim = ";" if text.splitlines()[0].count(";") > text.splitlines()[0].count(",") else ","
    rows = []
    for r in csv.DictReader(text.splitlines(), delimiter=delim):
        rows.append({(k or "").strip(): (v or "").strip() for k, v in r.items() if k and k.strip()})
    return rows


def read_game_metadata(path: Path) -> list[dict]:
    out = []
    for r in _read_csv(path):
        if not r.get("game"):
            continue
        out.append({
            "game": r["game"],
            "franchise": r.get("franchise") or None,
            "release_date": _date(r.get("release_date")),
            "price_model": r.get("price_model") or None,
            "art_style": r.get("art_style") or None,
            "live_service": _bool(r.get("live_service")),
            "nostalgia_ip": _bool(r.get("nostalgia_ip")),
            "platforms": r.get("platforms") or None,
            "notes": r.get("notes") or None,
        })
    return out


def read_video_versions(folder: Path) -> list[dict]:
    """All '<game> versions release dates.csv' files -> one list (video_id, version date, file)."""
    out, seen = [], set()
    for path in sorted(folder.glob("* versions release dates.csv")):
        n = 0
        for r in _read_csv(path):
            vid = r.get("video_id") or r.get("Content")   # Studio exports call the ID column "Content"
            if not vid:
                continue
            if vid in seen:
                raise SystemExit(f"{path.name}: video {vid} appears in more than one version file/row")
            seen.add(vid)
            out.append({"video_id": vid,
                        "version_release_date": _date(r.get("version_release_date")),
                        "source_file": path.name})
            n += 1
        print(f"  {path.name}: {n} videos")
    return out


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

    # 5. game metadata (release dates etc.) and the version/expansion date per video
    def _load_json(rows: list[dict], table: str, schema) -> None:
        job = client.load_table_from_json(
            rows, f"{client.project}.{DATASET}.{table}",
            job_config=bigquery.LoadJobConfig(
                schema=schema, write_disposition=bigquery.WriteDisposition.WRITE_TRUNCATE))
        job.result()
        print(f"{table}: {len(rows)} rows loaded")

    gm = md / "game_metadata.csv"
    if gm.exists():
        _load_json(read_game_metadata(gm), "game_metadata", GAME_META_SCHEMA)
    print("Version files:")
    _load_json(read_video_versions(md), "video_version", VIDEO_VERSION_SCHEMA)


if __name__ == "__main__":
    main()
