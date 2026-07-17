"""
Stage 1 — Data Collection (MBTA V3 API poller)
==============================================

Polls the four GTFS-Realtime-compliant MBTA V3 endpoints — /schedules,
/predictions, /vehicles, and /alerts — every 30 seconds and appends the
flattened records to per-line CSV files. This is exactly how the dataset
behind the paper was gathered: run in Google Colab over several days, then
saved to Excel/CSV for offline analysis.

Reference: GTFS-RT best practices recommend a ~30s polling cadence.
https://gtfs.org/documentation/realtime/realtime-best-practices/

NOTE
----
This script is provided for reproducibility and to document the methodology.
It is NOT required for the offline demo — Stages 2 and 3 run on the committed
snapshots in `sample_data/`. Running it live requires network access and an
MBTA API key (free): https://api-v3.mbta.com/

Usage
-----
    export MBTA_API_KEY=your_key_here      # or set in a .env file
    python src/collect_data.py --line Green-E --minutes 60
"""

from __future__ import annotations

import argparse
import os
import time
from datetime import datetime
from pathlib import Path

import requests

try:
    import pandas as pd
except ImportError:  # pragma: no cover - pandas only needed to run live
    pd = None

MBTA_BASE_URL = "https://api-v3.mbta.com"
ENDPOINTS = ("schedules", "predictions", "vehicles", "alerts")
POLL_INTERVAL_SECONDS = 30


def get_api_key() -> str | None:
    """Read the MBTA API key from the environment (never hard-code it)."""
    return os.getenv("MBTA_API_KEY")


def flatten(record: dict) -> dict:
    """Flatten one JSON:API resource into a single-level dict (dotted keys).

    Mirrors the column layout of the collected CSVs, e.g.
    `attributes.arrival_time`, `relationships.stop.data.id`.
    """
    flat: dict = {"id": record.get("id"), "type": record.get("type")}
    for key, value in record.get("attributes", {}).items():
        flat[f"attributes.{key}"] = value
    for rel, body in record.get("relationships", {}).items():
        data = body.get("data") if isinstance(body, dict) else None
        if isinstance(data, dict):
            flat[f"relationships.{rel}.data.id"] = data.get("id")
            flat[f"relationships.{rel}.data.type"] = data.get("type")
    flat["fetched_at"] = datetime.now().isoformat()
    return flat


def poll_endpoint(endpoint: str, route_id: str, api_key: str | None) -> list[dict]:
    """Fetch one endpoint for one route and return flattened records."""
    params = {"filter[route]": route_id}
    if endpoint == "alerts":  # alerts filter differs slightly
        params = {"filter[route]": route_id}
    if api_key:
        params["api_key"] = api_key
    resp = requests.get(f"{MBTA_BASE_URL}/{endpoint}", params=params, timeout=15)
    resp.raise_for_status()
    return [flatten(r) for r in resp.json().get("data", [])]


def append_csv(rows: list[dict], path: Path) -> None:
    """Append rows to a CSV, writing the header only once."""
    if not rows or pd is None:
        return
    df = pd.DataFrame(rows)
    df.to_csv(path, mode="a", header=not path.exists(), index=False)


def collect(route_id: str, minutes: int, out_dir: Path) -> None:
    """Poll every endpoint for `route_id` every 30s for `minutes` minutes."""
    if pd is None:
        raise SystemExit("pandas is required to run the live collector: pip install pandas")

    out_dir.mkdir(parents=True, exist_ok=True)
    api_key = get_api_key()
    if not api_key:
        print("! No MBTA_API_KEY set — polling anonymously (subject to rate limits).")

    deadline = time.time() + minutes * 60
    poll = 0
    while time.time() < deadline:
        poll += 1
        for endpoint in ENDPOINTS:
            try:
                rows = poll_endpoint(endpoint, route_id, api_key)
                append_csv(rows, out_dir / f"{endpoint}_{route_id}.csv")
                print(f"[poll {poll}] {endpoint}: {len(rows)} records")
            except requests.RequestException as exc:
                print(f"[poll {poll}] {endpoint}: error {exc}")
        time.sleep(POLL_INTERVAL_SECONDS)

    print(f"Done. Collected {poll} polls into {out_dir}/")


def main() -> None:
    parser = argparse.ArgumentParser(description="MBTA V3 API 30s poller (Stage 1).")
    parser.add_argument("--line", default="Green-E", help="Route id, e.g. Green-E, Green-D, Red")
    parser.add_argument("--minutes", type=int, default=60, help="How long to poll")
    parser.add_argument("--out", default="data", help="Output directory for CSVs")
    args = parser.parse_args()
    collect(args.line, args.minutes, Path(args.out))


if __name__ == "__main__":
    main()
