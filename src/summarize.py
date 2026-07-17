"""
Stage 3 — LLM Summarization (analytics + multi-source alerts -> bulletin)
========================================================================

Implements the paper's winning approach (Experiment 4.4): combine the
Stage 2 analytics snapshot with a multi-source alert feed (official MBTA
alerts + social media + event schedules) and ask an LLM to produce a
compact, trip-specific bulletin. Grounding the model in verified analytics
is what makes the output reliable instead of hallucinated.

By default this runs OFFLINE: it assembles the exact prompt and returns the
saved reference bulletin, so anyone can clone the repo and see the result
with zero setup and no API key. Pass --live to call the real OpenAI API.

Usage
-----
    python src/summarize.py                 # offline, reproduces the paper's bulletin
    python src/summarize.py --live          # calls OpenAI (needs OPENAI_API_KEY)
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

# Ensure Unicode (arrows, emoji) print on Windows consoles too.
try:
    sys.stdout.reconfigure(encoding="utf-8")
except (AttributeError, ValueError):
    pass

REPO_ROOT = Path(__file__).resolve().parent.parent
ANALYTICS = REPO_ROOT / "sample_data" / "analytics_report.txt"
ALERTS = REPO_ROOT / "sample_data" / "alerts_multisource.md"
BULLETIN = REPO_ROOT / "outputs" / "trip_bulletin.md"

TRIP = "North Station -> Park Street at 4 PM today (Green Line)"

SYSTEM_PROMPT = (
    "You are a helpful MBTA transit assistant. Using the analytics report and "
    "the multi-source alert feed, write a compact, scannable bulletin for the "
    "rider's specific trip. Include ONLY information that could directly affect "
    "their route. Group into 'Service Impact' and 'Nearby Event Impact'. "
    "Ground every claim in the provided data — do not invent details."
)


def build_prompt(analytics: str, alerts: str) -> str:
    """Assemble the trip-scoped, analytics-grounded prompt sent to the LLM."""
    return (
        f"Trip: {TRIP}\n\n"
        f"=== ANALYTICS REPORT (Stage 2) ===\n{analytics}\n\n"
        f"=== MULTI-SOURCE ALERTS ===\n{alerts}\n\n"
        "Write the rider bulletin now."
    )


def summarize_offline() -> str:
    """Return the saved reference bulletin (no API call)."""
    return BULLETIN.read_text(encoding="utf-8")


def summarize_live(prompt: str) -> str:
    """Call the real OpenAI API. Requires `openai` and OPENAI_API_KEY."""
    from openai import OpenAI  # imported lazily so offline mode needs no dependency

    client = OpenAI(api_key=os.environ["OPENAI_API_KEY"])
    resp = client.chat.completions.create(
        model="gpt-4o-mini",
        temperature=0.3,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": prompt},
        ],
    )
    return resp.choices[0].message.content.strip()


def main() -> None:
    parser = argparse.ArgumentParser(description="LLM trip-bulletin summarizer (Stage 3).")
    parser.add_argument("--live", action="store_true",
                        help="Call the real OpenAI API instead of the offline mock.")
    args = parser.parse_args()

    analytics = ANALYTICS.read_text(encoding="utf-8")
    alerts = ALERTS.read_text(encoding="utf-8")
    prompt = build_prompt(analytics, alerts)

    print("=" * 64)
    print(" STAGE 3 — LLM SUMMARIZATION")
    print("=" * 64)
    print(f"Trip: {TRIP}\n")

    if args.live:
        if not os.getenv("OPENAI_API_KEY"):
            raise SystemExit("--live requires OPENAI_API_KEY (set it in your environment or .env).")
        print("Calling OpenAI...\n")
        bulletin = summarize_live(prompt)
    else:
        print("[offline mode] Reproducing the paper's grounded bulletin. "
              "Use --live to call the real API.\n")
        bulletin = summarize_offline()

    print(bulletin)


if __name__ == "__main__":
    main()
