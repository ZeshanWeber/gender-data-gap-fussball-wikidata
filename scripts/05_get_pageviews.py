"""05_get_pageviews.py

Lädt monatliche Seitenaufrufe der deutschsprachigen Wikipedia-Artikel
für das Kalenderjahr 2025 über die Wikimedia Pageviews API.

Input:
- data/processed/sample_final.csv

Outputs:
- data/raw/pageviews_monthly_raw.csv   # monatliche Einzelwerte
- data/raw/pageviews_raw.csv           # aggregierte Werte je Person/Artikel
"""

from __future__ import annotations

import argparse
import time
from typing import Any
from urllib.parse import quote

import pandas as pd
import requests

from utils import DATA_PROCESSED, DATA_RAW, PROJECT_ROOT, USER_AGENT, ensure_directories

PAGEVIEWS_ENDPOINT = "https://wikimedia.org/api/rest_v1/metrics/pageviews/per-article"
PROJECT = "de.wikipedia.org"
ACCESS = "all-access"
AGENT = "user"
GRANULARITY = "monthly"
START = "2025010100"
END = "2025123100"
REQUEST_TIMEOUT = 60
MAX_RETRIES = 5
DEFAULT_SLEEP = 0.2


def article_to_api_title(title: str) -> str:
    """Bereitet einen Wikipedia-Titel für die Pageviews-API vor."""
    return quote(title.replace(" ", "_"), safe="")


def fetch_pageviews(title: str) -> tuple[list[dict[str, Any]], str]:
    """Lädt monatliche Pageviews für einen Artikel.

    Rückgabe: (items, status)
    """
    encoded_title = article_to_api_title(title)
    url = f"{PAGEVIEWS_ENDPOINT}/{PROJECT}/{ACCESS}/{AGENT}/{encoded_title}/{GRANULARITY}/{START}/{END}"
    headers = {"User-Agent": USER_AGENT, "Accept": "application/json"}

    last_error = ""
    for attempt in range(MAX_RETRIES):
        try:
            response = requests.get(url, headers=headers, timeout=REQUEST_TIMEOUT)
            if response.status_code == 404:
                return [], "not_found_or_no_pageviews"
            if response.status_code in {429, 500, 502, 503, 504} and attempt < MAX_RETRIES - 1:
                retry_after = response.headers.get("Retry-After")
                wait = float(retry_after) if retry_after and retry_after.isdigit() else 2**attempt
                time.sleep(wait)
                continue
            response.raise_for_status()
            return response.json().get("items", []), "ok"
        except Exception as exc:  # noqa: BLE001 - wird für spätere Prüfung gespeichert
            last_error = repr(exc)
            if attempt < MAX_RETRIES - 1:
                time.sleep(2**attempt)

    return [], f"error: {last_error}"


def summarize_pageviews(items: list[dict[str, Any]]) -> dict[str, object]:
    """Aggregiert monatliche Pageviews zu Variablen auf Artikelebene."""
    monthly = []
    for item in items:
        views = item.get("views")
        if views is not None:
            monthly.append(int(views))

    total = int(sum(monthly))
    months = len(monthly)
    mean = float(total / months) if months else 0.0

    return {
        "pageviews_total_2025": total,
        "pageviews_monthly_mean_2025": mean,
        "pageviews_months_available": months,
        "pageviews_available": int(months > 0),
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Pageviews für finale Stichprobe abrufen.")
    parser.add_argument("--sleep", type=float, default=DEFAULT_SLEEP, help="Pause zwischen API-Abfragen.")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    ensure_directories()

    input_path = DATA_PROCESSED / "sample_final.csv"
    if not input_path.exists():
        raise FileNotFoundError(f"Datei nicht gefunden: {input_path}. Bitte zuerst 02_create_sample.py ausführen.")

    sample = pd.read_csv(input_path)
    rows: list[dict[str, Any]] = []
    monthly_rows: list[dict[str, object]] = []

    for index, row in sample.iterrows():
        qid = row["qid"]
        title = str(row["dewiki_title"])
        print(f"[{index + 1}/{len(sample)}] Lade Pageviews: {title}")

        items, status = fetch_pageviews(title)
        summary = summarize_pageviews(items)

        for item in items:
            monthly_rows.append(
                {
                    "qid": qid,
                    "dewiki_title": title,
                    "timestamp": item.get("timestamp"),
                    "views": item.get("views"),
                    "pageviews_status": status,
                }
            )

        rows.append(
            {
                "qid": qid,
                "dewiki_title": title,
                "pageviews_status": status,
                **summary,
            }
        )
        time.sleep(args.sleep)

    pageviews = pd.DataFrame(rows)
    monthly_pageviews = pd.DataFrame(monthly_rows)

    output_path = DATA_RAW / "pageviews_raw.csv"
    monthly_output_path = DATA_RAW / "pageviews_monthly_raw.csv"
    pageviews.to_csv(output_path, index=False, encoding="utf-8")
    monthly_pageviews.to_csv(monthly_output_path, index=False, encoding="utf-8")
    print(f"Gespeichert: {output_path.relative_to(PROJECT_ROOT)} ({len(pageviews)} Zeilen)")
    print(f"Gespeichert: {monthly_output_path.relative_to(PROJECT_ROOT)} ({len(monthly_pageviews)} Zeilen)")


if __name__ == "__main__":
    main()
