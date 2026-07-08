"""00_check_environment.py

Prüft vor dem Start der Analyse, ob die lokale Umgebung vorbereitet ist.

Checks:
- wichtige Python-Pakete importierbar
- Projektordner vorhanden/anlegbar
- Wikidata Query Service erreichbar
- deutschsprachige Wikipedia API erreichbar
- Wikimedia Pageviews API erreichbar

Dieses Skript verändert keine Forschungsdaten. Es dient nur der Diagnose.
"""

from __future__ import annotations

import importlib
from dataclasses import dataclass
from typing import Callable

import requests

from utils import DATA_PROCESSED, DATA_RAW, FIGURES, USER_AGENT, ensure_directories

TIMEOUT = 12

REQUIRED_PACKAGES = [
    "pandas",
    "requests",
    "numpy",
    "matplotlib",
    "mwparserfromhell",
    "scipy",
]


@dataclass
class CheckResult:
    name: str
    ok: bool
    detail: str


def check_packages() -> list[CheckResult]:
    results: list[CheckResult] = []
    for package in REQUIRED_PACKAGES:
        try:
            importlib.import_module(package)
            results.append(CheckResult(f"Paket: {package}", True, "importierbar"))
        except Exception as exc:  # noqa: BLE001 - Diagnoseausgabe
            results.append(CheckResult(f"Paket: {package}", False, repr(exc)))
    return results


def check_directories() -> list[CheckResult]:
    try:
        ensure_directories()
        dirs = [DATA_RAW, DATA_PROCESSED, FIGURES]
        return [CheckResult(f"Ordner: {path}", path.exists(), "vorhanden") for path in dirs]
    except Exception as exc:  # noqa: BLE001 - Diagnoseausgabe
        return [CheckResult("Projektordner", False, repr(exc))]


def http_check(name: str, func: Callable[[], requests.Response]) -> CheckResult:
    try:
        response = func()
        ok = 200 <= response.status_code < 400
        detail = f"HTTP {response.status_code}"
        if not ok:
            detail += f" - {response.text[:120]}"
        return CheckResult(name, ok, detail)
    except Exception as exc:  # noqa: BLE001 - Diagnoseausgabe
        return CheckResult(name, False, repr(exc))


def check_apis() -> list[CheckResult]:
    headers = {"User-Agent": USER_AGENT, "Accept": "application/json"}

    return [
        http_check(
            "Wikidata Query Service",
            lambda: requests.get(
                "https://query.wikidata.org/sparql",
                params={"query": "ASK { wd:Q42 wdt:P31 wd:Q5 }", "format": "json"},
                headers={"User-Agent": USER_AGENT, "Accept": "application/sparql-results+json"},
                timeout=TIMEOUT,
            ),
        ),
        http_check(
            "de.wikipedia.org API",
            lambda: requests.get(
                "https://de.wikipedia.org/w/api.php",
                params={"action": "query", "format": "json", "titles": "Fußball"},
                headers=headers,
                timeout=TIMEOUT,
            ),
        ),
        http_check(
            "Wikimedia Pageviews API",
            lambda: requests.get(
                "https://wikimedia.org/api/rest_v1/metrics/pageviews/per-article/de.wikipedia.org/all-access/user/Fu%C3%9Fball/monthly/2025010100/2025013100",
                headers=headers,
                timeout=TIMEOUT,
            ),
        ),
    ]


def print_results(results: list[CheckResult]) -> bool:
    all_ok = True
    for result in results:
        marker = "OK" if result.ok else "FEHLER"
        print(f"[{marker}] {result.name}: {result.detail}")
        all_ok = all_ok and result.ok
    return all_ok


def main() -> None:
    results = []
    results.extend(check_packages())
    results.extend(check_directories())
    results.extend(check_apis())

    print("\nUmgebungscheck")
    print("================")
    all_ok = print_results(results)

    if all_ok:
        print("\nAlle Checks erfolgreich. Die Pipeline kann gestartet werden.")
    else:
        print("\nMindestens ein Check ist fehlgeschlagen. Bitte Ausgabe prüfen, bevor die Pipeline gestartet wird.")


if __name__ == "__main__":
    main()
