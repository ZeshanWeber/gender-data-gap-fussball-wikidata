"""03_get_wikidata_variables.py

Lädt Wikidata-Detailvariablen für die finale Stichprobe.

Warum erst nach der Stichprobenziehung?
Die Kandidatenlisten können sehr groß sein. Für H1 und den Wikidata-Teil von H3
brauchen wir die Detailvariablen nur für die finale Stichprobe. Dadurch bleibt
die SPARQL-Abfrage deutlich schneller und stabiler.

Input:
- data/processed/sample_final.csv

Output:
- data/raw/wikidata_variables_raw.csv
"""

from __future__ import annotations

import argparse
import time
from typing import Any, Iterable

import pandas as pd
import requests

from utils import DATA_PROCESSED, DATA_RAW, PROJECT_ROOT, USER_AGENT, ensure_directories

WIKIDATA_SPARQL_ENDPOINT = "https://query.wikidata.org/sparql"
DEFAULT_BATCH_SIZE = 50
DEFAULT_TIMEOUT = 90
DEFAULT_SLEEP = 0.5
MAX_RETRIES = 5

BOOL_COLUMNS = [
    "has_birth_date",
    "has_birth_place",
    "has_citizenship",
    "has_position",
    "has_team",
    "has_image",
    "has_award",
    "has_height",
    "has_spouse",
    "has_child",
    "has_unmarried_partner",
]

OUTPUT_COLUMNS = [
    "qid",
    "statement_count",
    "sitelink_count",
    *BOOL_COLUMNS,
    "wikidata_variables_status",
]


def chunks(values: list[str], size: int) -> Iterable[list[str]]:
    """Teilt eine Liste in Batches."""
    for start in range(0, len(values), size):
        yield values[start : start + size]


def build_query(qids: list[str]) -> str:
    """Erstellt eine SPARQL-Abfrage für einen Batch von QIDs."""
    values = " ".join(f"wd:{qid}" for qid in qids)
    return f"""
SELECT ?person ?statement_count ?sitelink_count
       ?has_birth_date ?has_birth_place ?has_citizenship ?has_position ?has_team
       ?has_image ?has_award ?has_height ?has_spouse ?has_child ?has_unmarried_partner
WHERE {{
  VALUES ?person {{ {values} }}

  ?person wikibase:statements ?statement_count ;
          wikibase:sitelinks ?sitelink_count .

  BIND(EXISTS {{ ?person wdt:P569 [] }} AS ?has_birth_date)          # Geburtsdatum
  BIND(EXISTS {{ ?person wdt:P19 [] }} AS ?has_birth_place)          # Geburtsort
  BIND(EXISTS {{ ?person wdt:P27 [] }} AS ?has_citizenship)          # Staatsangehörigkeit
  BIND(EXISTS {{ ?person wdt:P413 [] }} AS ?has_position)            # Spielposition
  BIND(EXISTS {{ ?person wdt:P54 [] }} AS ?has_team)                 # Team/Verein
  BIND(EXISTS {{ ?person wdt:P18 [] }} AS ?has_image)                # Bild
  BIND(EXISTS {{ ?person wdt:P166 [] }} AS ?has_award)               # Auszeichnung
  BIND(EXISTS {{ ?person wdt:P2048 [] }} AS ?has_height)             # Körpergröße
  BIND(EXISTS {{ ?person wdt:P26 [] }} AS ?has_spouse)               # Ehepartner:in
  BIND(EXISTS {{ ?person wdt:P40 [] }} AS ?has_child)                # Kind
  BIND(EXISTS {{ ?person wdt:P451 [] }} AS ?has_unmarried_partner)   # unverheiratete:r Partner:in
}}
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
                wait = float(retry_after) if retry_after and retry_after.isdigit() else 2**attempt
                print(f"Temporärer Wikidata-Fehler {response.status_code}. Neuer Versuch in {wait:.1f}s ...")
                time.sleep(wait)
                continue
            response.raise_for_status()
            return response.json()["results"]["bindings"]
        except Exception as exc:  # noqa: BLE001 - wird nach allen Versuchen lesbar gemeldet
            last_error = exc
            if attempt < MAX_RETRIES - 1:
                wait = 2**attempt
                print(f"SPARQL-Abfrage fehlgeschlagen. Neuer Versuch in {wait:.1f}s ...")
                time.sleep(wait)

    raise RuntimeError("Wikidata-Variablenabfrage endgültig fehlgeschlagen.") from last_error


def value(binding: dict[str, Any], key: str) -> str | None:
    """Extrahiert einen Wert aus einem SPARQL-Binding."""
    if key not in binding:
        return None
    return binding[key].get("value")


def parse_bool(text: str | None) -> bool:
    """Konvertiert SPARQL-Boolean-Literale in Python-Booleans."""
    return str(text).lower() == "true"


def qid_from_uri(uri: str | None) -> str | None:
    """Extrahiert eine QID aus einer Wikidata-URI."""
    if not uri:
        return None
    return uri.rstrip("/").split("/")[-1]


def normalize_binding(binding: dict[str, Any]) -> dict[str, Any]:
    """Wandelt ein SPARQL-Binding in eine flache Tabellenzeile um."""
    row: dict[str, Any] = {
        "qid": qid_from_uri(value(binding, "person")),
        "statement_count": int(value(binding, "statement_count") or 0),
        "sitelink_count": int(value(binding, "sitelink_count") or 0),
        "wikidata_variables_status": "ok",
    }
    for col in BOOL_COLUMNS:
        row[col] = parse_bool(value(binding, col))
    return row


def fetch_variables(qids: list[str], *, batch_size: int, timeout: int, sleep: float) -> pd.DataFrame:
    """Lädt Detailvariablen für alle QIDs der Stichprobe."""
    rows: list[dict[str, Any]] = []
    batches = list(chunks(qids, batch_size))

    for batch_index, batch_qids in enumerate(batches, start=1):
        print(f"Lade Wikidata-Variablen: Batch {batch_index}/{len(batches)} ({len(batch_qids)} QIDs) ...")
        bindings = request_sparql(build_query(batch_qids), timeout=timeout)
        rows.extend(normalize_binding(binding) for binding in bindings)
        time.sleep(sleep)

    if not rows:
        return pd.DataFrame(columns=OUTPUT_COLUMNS)
    return pd.DataFrame(rows).drop_duplicates(subset=["qid"]).reset_index(drop=True)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Wikidata-Detailvariablen für finale Stichprobe abrufen.")
    parser.add_argument("--batch-size", type=int, default=DEFAULT_BATCH_SIZE)
    parser.add_argument("--timeout", type=int, default=DEFAULT_TIMEOUT)
    parser.add_argument("--sleep", type=float, default=DEFAULT_SLEEP)
    return parser.parse_args()


def main() -> None:
    ensure_directories()
    args = parse_args()

    input_path = DATA_PROCESSED / "sample_final.csv"
    if not input_path.exists():
        raise FileNotFoundError(f"Datei fehlt: {input_path}. Bitte zuerst 02_create_sample.py ausführen.")

    sample = pd.read_csv(input_path)
    qids = sample["qid"].dropna().astype(str).drop_duplicates().tolist()
    if not qids:
        raise ValueError("sample_final.csv enthält keine QIDs.")

    variables = fetch_variables(qids, batch_size=args.batch_size, timeout=args.timeout, sleep=args.sleep)

    # Sicherstellen, dass jede Stichprobenperson eine Zeile erhält.
    qid_frame = pd.DataFrame({"qid": qids})
    variables = qid_frame.merge(variables, on="qid", how="left")
    variables["wikidata_variables_status"] = variables["wikidata_variables_status"].fillna("missing_after_query")
    for col in ["statement_count", "sitelink_count"]:
        variables[col] = pd.to_numeric(variables[col], errors="coerce").fillna(0).astype(int)
    for col in BOOL_COLUMNS:
        variables[col] = variables[col].fillna(False).astype(bool)

    variables = variables[OUTPUT_COLUMNS]
    output_path = DATA_RAW / "wikidata_variables_raw.csv"
    variables.to_csv(output_path, index=False, encoding="utf-8")
    print(f"Gespeichert: {output_path.relative_to(PROJECT_ROOT)} ({len(variables)} Zeilen)")


if __name__ == "__main__":
    main()
