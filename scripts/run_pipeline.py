"""Führt die gesamte Pipeline der Reihe nach aus.

Hinweis: Die Pipeline ruft Wikidata, Wikipedia und die Wikimedia Pageviews API ab.
Dafür ist eine Internetverbindung erforderlich.

Für die Abgabe wurde die Kandidatenabfrage bewusst auf drei Seiten mit jeweils
100 Treffern pro Geschlechtergruppe begrenzt. Diese Einstellung erzeugte genug
Kandidat:innen für eine balancierte Stichprobe von 100 Frauen und 100 Männern
und reduzierte Timeouts beim Wikidata Query Service.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

SCRIPTS: list[list[str]] = [
    ["00_check_environment.py"],
    ["01_get_wikidata_candidates.py", "--max-pages", "3", "--page-size", "100", "--timeout", "120"],
    ["02_create_sample.py"],
    ["03_get_wikidata_variables.py"],
    ["04_get_wikipedia_articles.py"],
    ["05_get_pageviews.py"],
    ["06_create_variables.py"],
    ["07_analysis_figures.py"],
]


def main() -> None:
    script_dir = Path(__file__).resolve().parent
    for command in SCRIPTS:
        script = command[0]
        args = command[1:]
        path = script_dir / script
        print(f"\n=== Starte {script} {' '.join(args)} ===")
        subprocess.run([sys.executable, str(path), *args], check=True)
    print("\nPipeline abgeschlossen.")


if __name__ == "__main__":
    main()
