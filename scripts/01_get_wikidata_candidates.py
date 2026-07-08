"""01_get_wikidata_candidates.py

Lädt Kandidat:innen aus Wikidata.

Einschlusskriterien in der Standardversion:
- Tätigkeit: association football player (P106 = Q937857)
- Sport: association football (P641 = Q2736)
- Geschlecht: weiblich oder männlich
- vorhandener deutschsprachiger Wikipedia-Artikel

Warum zusätzlich P641?
Die direkte Tätigkeit P106 = Q937857 ist schnell, kann aber wegen einzelner
inkonsistenter Wikidata-Einträge fachlich unsaubere Treffer enthalten. Der
zusätzliche Sport-Filter P641 = Q2736 erhöht die Präzision der Stichprobe.

Hinweis zur Performance:
Die Abfrage verzichtet bewusst auf den Wikidata-Label-Service und standardmäßig
auch auf ORDER BY. Dadurch ist sie für den Wikidata Query Service deutlich
stabiler. Detailvariablen werden erst nach der Stichprobenziehung abgefragt.

Output:
- data/raw/wikidata_candidates_female.csv
- data/raw/wikidata_candidates_male.csv
"""

from __future__ import annotations

import argparse
import time
from typing import Any
from urllib.parse import unquote

import pandas as pd
import requests

from utils import DATA_RAW, PROJECT_ROOT, USER_AGENT, ensure_directories

WIKIDATA_SPARQL_ENDPOINT = "https://query.wikidata.org/sparql"

DEFAULT_PAGE_SIZE = 100
DEFAULT_TIMEOUT = 120
DEFAULT_SLEEP = 1.0
MAX_RETRIES = 6

GENDERS = {
    "female": {
        "qid": "Q6581072",
        "label_de": "weiblich",
        "output": DATA_RAW / "wikidata_candidates_female.csv",
    },
    "male": {
        "qid": "Q6581097",
        "label_de": "männlich",
        "output": DATA_RAW / "wikidata_candidates_male.csv",
    },
}

SELECTED_COLUMNS = [
    "qid",
    "wikidata_url",
    "name",
    "gender_qid",
    "gender",
    "dewiki_title",
    "dewiki_url",
]


def occupation_pattern(query_mode: str) -> str:
    """Gibt den SPARQL-Teil für die Tätigkeit zurück."""
    if query_mode == "subclass":
        # Breiter, aber deutlich langsamer/fehleranfälliger.
        return "?person wdt:P106/wdt:P279* wd:Q937857 ."
    if query_mode == "direct":
        # Schnellere und für die Stichprobe ausreichende Standardvariante.
        return "?person wdt:P106 wd:Q937857 ."
    raise ValueError(f"Unbekannter query_mode: {query_mode}")


def sport_pattern(require_sport: bool) -> str:
    """Gibt optional den SPARQL-Teil für den Sport-Filter zurück."""
    if not require_sport:
        return ""
    # Q2736 = association football, P641 = sport.
    return "?person wdt:P641 wd:Q2736 ."


def build_query(
    gender_qid: str,
    limit: int,
    offset: int,
    query_mode: str,
    ordered: bool = False,
    require_sport: bool = True,
) -> str:
    """Erstellt eine leichte SPARQL-Abfrage für eine Geschlechtergruppe."""
    order_clause = "ORDER BY ?person" if ordered else ""
    return f"""
SELECT DISTINCT ?person ?article ?dewiki_title
WHERE {{
  ?person wdt:P21 wd:{gender_qid} .
  {occupation_pattern(query_mode)}
  {sport_pattern(require_sport)}

  ?article schema:about ?person ;
           schema:isPartOf <https://de.wikipedia.org/> ;
           schema:name ?dewiki_title .
}}
{order_clause}
LIMIT {limit}
OFFSET {offset}
"""


def request_sparql(query: str, timeout: int) -> list[dict[str, Any]]:
    """Sendet eine SPARQL-Abfrage an Wikidata und gibt die Bindings zurück."""
    headers = {
        "User-Agent": USER_AGENT,
        "Accept": "application/sparql-results+json",
    }

    last_error: Exception | None = None
    for attempt in range(MAX_RETRIES):
        try:
            response = requests.get(
                WIKIDATA_SPARQL_ENDPOINT,
                params={"query": query, "format": "json"},
                headers=headers,
                timeout=timeout,
            )
            if response.status_code in {429, 500, 502, 503, 504} and attempt < MAX_RETRIES - 1:
                retry_after = response.headers.get("Retry-After")
                wait = float(retry_after) if retry_after and retry_after.isdigit() else min(30, 2**attempt)
                print(f"Temporärer Wikidata-Fehler {response.status_code}. Neuer Versuch in {wait:.1f}s ...")
                time.sleep(wait)
                continue
            response.raise_for_status()
            return response.json()["results"]["bindings"]
        except Exception as exc:  # noqa: BLE001 - wird nach allen Versuchen lesbar gemeldet
            last_error = exc
            if attempt < MAX_RETRIES - 1:
                wait = min(30, 2**attempt)
                print(f"SPARQL-Abfrage fehlgeschlagen. Neuer Versuch in {wait:.1f}s ...")
                time.sleep(wait)

    raise RuntimeError("Wikidata-SPARQL-Abfrage endgültig fehlgeschlagen.") from last_error


def value(binding: dict[str, Any], key: str) -> str | None:
    """Extrahiert einen Wert aus einem SPARQL-Binding."""
    if key not in binding:
        return None
    return binding[key].get("value")


def qid_from_uri(uri: str | None) -> str | None:
    """Extrahiert eine QID aus einer Wikidata-URI."""
    if not uri:
        return None
    return uri.rstrip("/").split("/")[-1]


def clean_title(title: str | None) -> str:
    """Bereitet den deutschen Wikipedia-Titel als gut lesbaren Namen auf."""
    if not title:
        return ""
    return unquote(title).replace("_", " ")


def normalize_binding(binding: dict[str, Any], gender_qid: str, gender_label: str) -> dict[str, Any]:
    """Wandelt ein SPARQL-Binding in eine flache Tabellenzeile um."""
    person_uri = value(binding, "person")
    article_url = value(binding, "article") or ""
    title = value(binding, "dewiki_title") or ""
    qid = qid_from_uri(person_uri)

    return {
        "qid": qid,
        "wikidata_url": person_uri,
        "name": clean_title(title) or qid,
        "gender_qid": gender_qid,
        "gender": gender_label,
        "dewiki_title": title,
        "dewiki_url": article_url,
    }


def fetch_candidates_for_gender(
    gender_key: str,
    gender_config: dict[str, Any],
    *,
    page_size: int,
    timeout: int,
    sleep: float,
    max_pages: int | None,
    query_mode: str,
    ordered: bool,
    require_sport: bool,
) -> pd.DataFrame:
    """Lädt Kandidat:innen für eine Geschlechtergruppe per Pagination."""
    all_rows: list[dict[str, Any]] = []
    offset = 0
    page = 1

    while True:
        if max_pages is not None and page > max_pages:
            print(f"Maximale Seitenzahl für {gender_key} erreicht: {max_pages}")
            break

        print(
            f"Lade {gender_key}: Seite {page}, Offset {offset}, "
            f"query_mode={query_mode}, ordered={ordered}, require_sport={require_sport} ..."
        )
        query = build_query(
            gender_config["qid"],
            limit=page_size,
            offset=offset,
            query_mode=query_mode,
            ordered=ordered,
            require_sport=require_sport,
        )
        bindings = request_sparql(query, timeout=timeout)

        if not bindings:
            break

        all_rows.extend(
            normalize_binding(
                binding,
                gender_qid=gender_config["qid"],
                gender_label=gender_config["label_de"],
            )
            for binding in bindings
        )

        if len(bindings) < page_size:
            break

        offset += page_size
        page += 1
        time.sleep(sleep)

    df = pd.DataFrame(all_rows)
    if df.empty:
        return pd.DataFrame(columns=SELECTED_COLUMNS)

    df = df.dropna(subset=["qid", "dewiki_title"])
    df = df.drop_duplicates(subset=["qid"]).sort_values("qid").reset_index(drop=True)
    return df[SELECTED_COLUMNS]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Wikidata-Kandidat:innen abrufen.")
    parser.add_argument("--page-size", type=int, default=DEFAULT_PAGE_SIZE)
    parser.add_argument("--timeout", type=int, default=DEFAULT_TIMEOUT)
    parser.add_argument("--sleep", type=float, default=DEFAULT_SLEEP)
    parser.add_argument(
        "--max-pages",
        type=int,
        default=None,
        help="Optional für Tests: maximale Zahl SPARQL-Seiten pro Geschlechtergruppe.",
    )
    parser.add_argument(
        "--query-mode",
        choices=["direct", "subclass"],
        default="direct",
        help="direct ist schneller; subclass ist breiter, aber oft zu langsam für Wikidata.",
    )
    parser.add_argument(
        "--ordered",
        action="store_true",
        help="Optional: ORDER BY ?person aktivieren. Stabiler reproduzierbar, aber deutlich langsamer.",
    )
    parser.add_argument(
        "--no-sport-filter",
        action="store_true",
        help="Deaktiviert den zusätzlichen P641=Q2736-Filter. Nur als Fallback nutzen.",
    )
    return parser.parse_args()


def main() -> None:
    ensure_directories()
    args = parse_args()
    require_sport = not args.no_sport_filter

    print("Hinweis: Diese Version nutzt direkte P106-Abfrage mit P641=Q2736 und ohne ORDER BY.")

    for gender_key, gender_config in GENDERS.items():
        output_path = gender_config["output"]
        df = fetch_candidates_for_gender(
            gender_key,
            gender_config,
            page_size=args.page_size,
            timeout=args.timeout,
            sleep=args.sleep,
            max_pages=args.max_pages,
            query_mode=args.query_mode,
            ordered=args.ordered,
            require_sport=require_sport,
        )
        df.to_csv(output_path, index=False, encoding="utf-8")
        print(f"Gespeichert: {output_path.relative_to(PROJECT_ROOT)} ({len(df)} Zeilen)")


if __name__ == "__main__":
    main()
