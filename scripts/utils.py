"""Gemeinsame Hilfsfunktionen für die Analysepipeline."""

from __future__ import annotations

import time
from pathlib import Path
from typing import Any

import pandas as pd
import requests

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_RAW = PROJECT_ROOT / "data" / "raw"
DATA_PROCESSED = PROJECT_ROOT / "data" / "processed"
FIGURES = PROJECT_ROOT / "figures"

USER_AGENT = "GenderBiasFootballStudy/0.1 (student project; contact: your-email@example.com)"


def ensure_directories() -> None:
    """Legt die Standardordner an, falls sie noch nicht existieren."""
    DATA_RAW.mkdir(parents=True, exist_ok=True)
    DATA_PROCESSED.mkdir(parents=True, exist_ok=True)
    FIGURES.mkdir(parents=True, exist_ok=True)


def request_json(
    url: str,
    *,
    params: dict[str, Any] | None = None,
    headers: dict[str, str] | None = None,
    timeout: int = 60,
    sleep_after: float = 0.0,
    max_retries: int = 5,
) -> dict[str, Any]:
    """Ruft eine JSON-API mit einfachen Wiederholungsversuchen ab.

    Die Funktion ist bewusst klein gehalten, damit die Pipeline auch für andere
    Studierende gut nachvollziehbar bleibt. Bei temporären Serverfehlern oder
    Rate-Limits wird mit wachsender Pause erneut versucht.
    """
    merged_headers = {"User-Agent": USER_AGENT, "Accept": "application/json"}
    if headers:
        merged_headers.update(headers)

    last_error: Exception | None = None
    for attempt in range(max_retries):
        try:
            response = requests.get(url, params=params, headers=merged_headers, timeout=timeout)
            if response.status_code in {429, 500, 502, 503, 504} and attempt < max_retries - 1:
                retry_after = response.headers.get("Retry-After")
                wait = float(retry_after) if retry_after and retry_after.isdigit() else 2**attempt
                time.sleep(wait)
                continue
            response.raise_for_status()
            data = response.json()
            if sleep_after > 0:
                time.sleep(sleep_after)
            return data
        except Exception as exc:  # noqa: BLE001 - Fehler wird nach allen Versuchen gemeldet
            last_error = exc
            if attempt < max_retries - 1:
                time.sleep(2**attempt)

    raise RuntimeError(f"API-Abfrage fehlgeschlagen: {url}") from last_error


def normalize_bool_columns(df: pd.DataFrame, columns: list[str]) -> pd.DataFrame:
    """Konvertiert boolesche Spalten robust in 0/1-Werte."""
    result = df.copy()

    def to_int_bool(value: Any) -> int:
        if pd.isna(value):
            return 0
        if isinstance(value, bool):
            return int(value)
        if isinstance(value, (int, float)):
            return int(value != 0)
        return int(str(value).strip().casefold() in {"true", "1", "yes", "ja", "wahr"})

    for col in columns:
        if col not in result.columns:
            result[col] = 0
        result[col] = result[col].map(to_int_bool).astype(int)
    return result
