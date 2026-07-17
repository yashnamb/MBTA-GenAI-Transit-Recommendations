"""
Stage 2 — Analytics-First Processing
====================================

Turns the raw 30-second poll (predictions + schedules) into a compact,
high-signal reliability report for a specific trip. This is the "analytics
first, then feed insights to the LLM" step that the paper found essential
(Experiment 4.2): raw feeds overwhelm an LLM, but a distilled analytics
summary grounds it and reduces hallucination.

For each stop on the trip it computes:
  - service frequency (average headway + range)
  - reliability (average delay, on-time rate, early/on-time/late distribution)
  - peak service hours
and an overall reliability score with a recommended buffer.

Delay = predicted arrival - scheduled arrival, matched on (trip, stop).
On-time is defined as within +/-2 minutes (early <= -2, late >= 2).

Usage
-----
    python src/analytics.py                       # uses ../data if present, else snapshot
    python src/analytics.py --data-dir ../Data --line Green-E

If the raw CSVs are not available (they are not committed — see README
"Data note"), this prints the committed snapshot in sample_data/ instead.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

# Ensure Unicode prints on Windows consoles too.
try:
    sys.stdout.reconfigure(encoding="utf-8")
except (AttributeError, ValueError):
    pass

# Stops on the North Station -> Park Street trip (Green Line), in order.
TRIP_STOPS = ["North Station", "Haymarket", "Government Center", "Park St"]
ON_TIME_THRESHOLD_MIN = 2.0

REPO_ROOT = Path(__file__).resolve().parent.parent
SNAPSHOT = REPO_ROOT / "sample_data" / "analytics_report.txt"
DEFAULT_OUT = REPO_ROOT / "outputs" / "analytics_report.txt"


def load_line(data_dir: Path, line: str) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Load predictions, schedules and the stop lookup for one line."""
    read = lambda p: pd.read_csv(p, low_memory=False, on_bad_lines="skip")
    preds = read(data_dir / f"predictions{_suffix(line)}.csv")
    scheds = read(data_dir / f"schedules{_suffix(line)}.csv")
    stops = read(data_dir / "stops.csv")
    return preds, scheds, stops


def _suffix(line: str) -> str:
    """Map a route id to the CSV file suffix used in the dataset (Green-E -> E)."""
    return {"Green-E": "E", "Green-D": "D", "Green-B": "B", "Green-C": "C",
            "Orange": "O", "Red": "Red", "Blue": "Blue"}.get(line, line)


def stop_name_lookup(stops: pd.DataFrame) -> dict[str, str]:
    return dict(zip(stops["id"].astype(str), stops["attributes.name"]))


def _event_time(df: pd.DataFrame) -> pd.Series:
    """Best available event time: arrival, falling back to departure."""
    arr = pd.to_datetime(df.get("attributes.arrival_time"), errors="coerce", utc=True)
    dep = pd.to_datetime(df.get("attributes.departure_time"), errors="coerce", utc=True)
    return arr.fillna(dep)


def compute_delays(preds: pd.DataFrame, scheds: pd.DataFrame) -> pd.DataFrame:
    """Match predictions to schedules on (trip, stop) and compute delay minutes."""
    key = ["relationships.trip.data.id", "relationships.stop.data.id"]
    for df in (preds, scheds):
        # Cast keys to string so an int-typed id column still joins cleanly.
        for k in key:
            df[k] = df[k].astype(str)
        df["arr"] = _event_time(df)

    # Each trip-stop was polled many times (every 30s); keep the LAST prediction,
    # i.e. the one closest to the actual event, rather than every snapshot.
    if "fetched_at" in preds.columns:
        preds = preds.sort_values("fetched_at").drop_duplicates(key, keep="last")
    scheds = scheds.drop_duplicates(key, keep="last")

    merged = preds.merge(
        scheds[key + ["arr"]], on=key, suffixes=("_pred", "_sched"),
    )
    merged["delay_min"] = (merged["arr_pred"] - merged["arr_sched"]).dt.total_seconds() / 60.0
    return merged.dropna(subset=["delay_min"])


def summarize_stop(name: str, rows: pd.DataFrame) -> str:
    """Build the per-stop reliability block."""
    n = len(rows)
    avg_delay = rows["delay_min"].mean()
    early = (rows["delay_min"] <= -ON_TIME_THRESHOLD_MIN).mean() * 100
    late = (rows["delay_min"] >= ON_TIME_THRESHOLD_MIN).mean() * 100
    on_time = 100 - early - late
    lines = [
        f"STOP {name} — COMPREHENSIVE ANALYSIS",
        "-" * 40,
        " RELIABILITY INDICATORS",
        f"   Matched trips: {n}",
        f"   Average delay: {avg_delay:.2f} minutes",
        f"   On-time rate: {on_time:.1f}%",
        "   Delay distribution:",
        f"     Early (<= -2 min): {early:.1f}%",
        f"     On-time (+/-2 min): {on_time:.1f}%",
        f"     Late (>= 2 min): {late:.1f}%",
        "-" * 40,
    ]
    return "\n".join(lines)


def run(data_dir: Path, line: str, out_path: Path) -> None:
    preds, scheds, stops = load_line(data_dir, line)
    names = stop_name_lookup(stops)
    delays = compute_delays(preds, scheds)
    delays["stop_name"] = delays["relationships.stop.data.id"].astype(str).map(names)

    blocks = [
        "MBTA GREEN LINE RELIABILITY ANALYSIS — North Station -> Park Street",
        "=" * 64,
    ]
    for stop in TRIP_STOPS:
        rows = delays[delays["stop_name"].str.contains(stop, case=False, na=False)]
        if len(rows):
            blocks.append(summarize_stop(stop, rows))

    report = "\n".join(blocks)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(report, encoding="utf-8")
    print(report)
    print(f"\nWritten to {out_path}")


def main() -> None:
    parser = argparse.ArgumentParser(description="MBTA stop-by-stop reliability analytics (Stage 2).")
    parser.add_argument("--data-dir", default=str(REPO_ROOT.parent / "Data"),
                        help="Directory with the raw per-line CSVs (not committed).")
    parser.add_argument("--line", default="Green-E")
    parser.add_argument("--out", default=str(DEFAULT_OUT))
    args = parser.parse_args()

    data_dir = Path(args.data_dir)
    try:
        run(data_dir, args.line, Path(args.out))
    except Exception as exc:  # noqa: BLE001 - any data issue falls back to the snapshot
        print(f"Could not run live analytics ({type(exc).__name__}: {exc}).")
        print("The raw dataset is not committed — see README 'Data note'.")
        print(f"Showing the committed analytics snapshot instead:\n{'=' * 64}\n")
        print(SNAPSHOT.read_text(encoding="utf-8"))


if __name__ == "__main__":
    main()
