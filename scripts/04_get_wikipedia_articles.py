"""04_get_wikipedia_articles.py

Ruft deutschsprachige Wikipedia-Artikel für die finale Stichprobe ab.

Input:
- data/processed/sample_final.csv

Output:
- data/raw/wikipedia_articles_raw.csv
"""

from __future__ import annotations

import argparse
import re
import time
from typing import Any

import mwparserfromhell
import pandas as pd

from utils import DATA_PROCESSED, DATA_RAW, ensure_directories, request_json

DEWIKI_API_URL = "https://de.wikipedia.org/w/api.php"


def clean_heading(raw_heading: str) -> str:
    """Entfernt einfache Wiki-Markup-Reste aus Abschnittsüberschriften."""
    return mwparserfromhell.parse(raw_heading).strip_code().strip()


def extract_section_headings(wikitext: str) -> list[str]:
    """Extrahiert Abschnittsüberschriften aus Wikitext."""
    headings = []
    for match in re.finditer(r"^(={2,6})\s*(.*?)\s*\1\s*$", wikitext, flags=re.MULTILINE):
        heading = clean_heading(match.group(2))
        if heading:
            headings.append(heading)
    return headings


def strip_wikitext(wikitext: str) -> str:
    """Wandelt Wikitext in annähernden Klartext um."""
    wikicode = mwparserfromhell.parse(wikitext)
    text = wikicode.strip_code(normalize=True, collapse=True)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def extract_wikitext(page: dict[str, Any]) -> str:
    """Extrahiert Wikitext aus der API-Antwort."""
    revisions = page.get("revisions", [])
    if not revisions:
        return ""
    slots = revisions[0].get("slots", {})
    main_slot = slots.get("main", {})
    return main_slot.get("content", "")


def fetch_article(title: str, sleep: float = 0.1) -> dict[str, object]:
    """Ruft Wikitext für einen Wikipedia-Artikel ab und bereitet ihn auf."""
    params = {
        "action": "query",
        "format": "json",
        "formatversion": "2",
        "prop": "revisions|info",
        "rvprop": "content",
        "rvslots": "main",
        "inprop": "url",
        "redirects": "1",
        "titles": title,
    }

    try:
        data = request_json(DEWIKI_API_URL, params=params, timeout=60, sleep_after=sleep)
        pages = data.get("query", {}).get("pages", [])
        if not pages:
            raise ValueError("Keine Seite in API-Antwort gefunden.")

        page = pages[0]
        if page.get("missing"):
            return {
                "pageid": None,
                "retrieved_title": page.get("title", title),
                "fullurl": "",
                "article_text": "",
                "article_length_chars": 0,
                "section_headings": "",
                "article_available": 0,
                "article_status": "missing",
            }

        wikitext = extract_wikitext(page)
        if not wikitext:
            raise ValueError("Kein Wikitext in API-Antwort gefunden.")

        text = strip_wikitext(wikitext)
        headings = extract_section_headings(wikitext)

        return {
            "pageid": page.get("pageid"),
            "retrieved_title": page.get("title", title),
            "fullurl": page.get("fullurl", ""),
            "article_text": text,
            "article_length_chars": len(text),
            "section_headings": "||".join(headings),
            "article_available": 1,
            "article_status": "ok",
        }
    except Exception as exc:  # noqa: BLE001 - Fehler wird bewusst für spätere Prüfung gespeichert
        time.sleep(sleep)
        return {
            "pageid": None,
            "retrieved_title": title,
            "fullurl": "",
            "article_text": "",
            "article_length_chars": 0,
            "section_headings": "",
            "article_available": 0,
            "article_status": f"error: {exc}",
        }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Wikipedia-Artikel für finale Stichprobe abrufen.")
    parser.add_argument("--sleep", type=float, default=0.1, help="Pause zwischen API-Abfragen in Sekunden.")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    ensure_directories()

    input_path = DATA_PROCESSED / "sample_final.csv"
    if not input_path.exists():
        raise FileNotFoundError(f"Datei fehlt: {input_path}. Bitte zuerst 02_create_sample.py ausführen.")

    sample = pd.read_csv(input_path)
    rows = []

    for idx, row in sample.iterrows():
        title = str(row["dewiki_title"])
        print(f"[{idx + 1}/{len(sample)}] Lade Artikel: {title}")
        article_data = fetch_article(title, sleep=args.sleep)
        rows.append({"qid": row["qid"], "dewiki_title": title, **article_data})

    articles = pd.DataFrame(rows)
    output_path = DATA_RAW / "wikipedia_articles_raw.csv"
    articles.to_csv(output_path, index=False, encoding="utf-8")
    print(f"Gespeichert: {output_path} ({len(articles)} Zeilen)")


if __name__ == "__main__":
    main()
