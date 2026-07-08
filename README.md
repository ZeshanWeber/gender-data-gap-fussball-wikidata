# Gender-Bias und Gender-Data-Gap im Fußball

Dieses Repository enthält Code, Daten und Projektdokumentation für eine Studienarbeit zu Gender-Aspekten in Wikidata und der deutschsprachigen Wikipedia. Untersucht wird eine geschlechterbalancierte Stichprobe von Fußballspielerinnen und Fußballspielern.

## Forschungsfrage

**Wie unterscheiden sich Einträge zu Fußballspielerinnen und Fußballspielern in Wikidata und der deutschsprachigen Wikipedia hinsichtlich Datenfülle, Sichtbarkeit und Familien-/Privatbezug?**

## Hypothesen

* **H1:** Wikidata-Einträge zu Fußballspielern weisen eine größere Datenfülle und stärkere Wikimedia-Verlinkung auf als Einträge zu Fußballspielerinnen.
* **H2:** Artikel über Fußballspieler erhalten auf der deutschsprachigen Wikipedia mehr Seitenaufrufe als Artikel über Fußballspielerinnen.
* **H3:** Der Anteil von Familien- und Privatbezügen unterscheidet sich zwischen Artikeln über Fußballspielerinnen und Fußballspieler.

## Datenquellen

* **Wikidata:** Stichprobenbildung und strukturierte Daten, insbesondere Statement Count, Sitelink Count, Basisinformationen und Familienangaben.
* **Deutschsprachige Wikipedia:** Artikeltexte und Abschnittsüberschriften für die regelbasierte Inhaltsanalyse.
* **Wikimedia Pageviews API:** Seitenaufrufe der deutschsprachigen Wikipedia-Artikel im Kalenderjahr 2025. Zusätzlich werden monatliche Rohwerte gespeichert.

## Repository-Struktur

```text
wikidata\_gender\_fussball/
├── README.md
├── requirements.txt
├── .gitignore
├── data/
│   ├── raw/
│   └── processed/
├── scripts/
│   ├── utils.py
│   ├── run\_pipeline.py
│   ├── 00\_check\_environment.py
│   ├── 01\_get\_wikidata\_candidates.py
│   ├── 02\_create\_sample.py
│   ├── 03\_get\_wikidata\_variables.py
│   ├── 04\_get\_wikipedia\_articles.py
│   ├── 05\_get\_pageviews.py
│   ├── 06\_create\_variables.py
│   └── 07\_analysis\_figures.py
├── figures/
├── paper/
│   ├── manuscript.docx
│   ├── manuscript.pdf
│   ├── references.bib
│   └── ki\_nutzung.md
└── docs/
    ├── codebook.md
    └── method\_notes.md
```

## Installation

Empfohlen wird Python 3.10 oder neuer.

```bash
python -m venv .venv
source .venv/bin/activate      # macOS/Linux
# .venv\\Scripts\\\\Activate.ps1   # Windows PowerShell
pip install -r requirements.txt
```

Unter Windows kann PowerShell die Aktivierung blockieren. Für die aktuelle Sitzung kann dies so gelöst werden:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass -Force
.\\.venv\\Scripts\\\\Activate.ps1
```

## Reproduktion der Analyse

Zuerst kann die lokale Umgebung geprüft werden:

```bash
python scripts/00\_check\_environment.py
```

Die wichtigsten Zwischendaten und Ergebnisse sind bereits im Repository gespeichert. Dadurch können die Analysevariablen und Grafiken ohne erneuten API-Abruf reproduziert werden:

```bash
python scripts/06\_create\_variables.py
python scripts/07\_analysis\_figures.py
```

Für eine Reproduktion ab API-Abruf wurde für diese Abgabe die folgende Kandidatenabfrage genutzt:

```bash
python scripts/01\_get\_wikidata\_candidates.py --max-pages 3 --page-size 100 --timeout 120
python scripts/02\_create\_sample.py
python scripts/03\_get\_wikidata\_variables.py
python scripts/04\_get\_wikipedia\_articles.py
python scripts/05\_get\_pageviews.py
python scripts/06\_create\_variables.py
python scripts/07\_analysis\_figures.py
```

Alternativ kann die gesamte Pipeline mit einem Befehl gestartet werden:

```bash
python scripts/run\_pipeline.py
```

Hinweis: API-Abfragen können je nach Auslastung des Wikidata Query Service temporär fehlschlagen. Die im Repository gespeicherten CSV-Dateien dokumentieren den für die Studienarbeit verwendeten Stand.

## Zentrale Outputs

```text
data/raw/wikidata\_candidates\_female.csv
data/raw/wikidata\_candidates\_male.csv
data/processed/sample\_final.csv
data/raw/wikidata\_variables\_raw.csv
data/raw/wikipedia\_articles\_raw.csv
data/raw/pageviews\_raw.csv
data/raw/pageviews\_monthly\_raw.csv
data/processed/analysis\_dataset.csv
data/processed/summary\_statistics.csv
data/processed/hypothesis\_summary.csv
figures/\\\*.png
```

## Wichtige Einstellungen

* Stichprobengröße: `SAMPLE\_SIZE\_PER\_GROUP = 100`
* Zufallsseed: `RANDOM\_SEED = 42`
* Pageview-Zeitraum: `2025010100` bis `2025123100`
* Tätigkeit in Wikidata: `P106 = Q937857` (`association football player`)
* Sport in Wikidata: `P641 = Q2736` (`association football`)
* Geschlecht in Wikidata: weiblich (`Q6581072`) und männlich (`Q6581097`)
* Wikipedia-Projekt: `de.wikipedia.org`

Für API-Abfragen wird ein User-Agent genutzt. Die Kontaktangabe kann bei Bedarf in `scripts/utils.py` angepasst werden.



## Manuskript

Das finale Manuskript liegt als Word-Datei und PDF unter:

```text
paper/manuscript.docx
paper/manuscript.pdf
```

Die PDF ist die für die Abgabe relevante Manuskriptversion. Die Word-Datei dient als bearbeitbare Fassung. Eine frühere Quarto-Version wurde nicht weiter als finale Manuskriptfassung verwendet.

## Methodischer Hinweis

Die Analyse umfasst nur Fußballspieler:innen, die bereits einen deutschsprachigen Wikipedia-Artikel besitzen. Dadurch untersucht das Projekt Unterschiede innerhalb der vorhandenen Wikipedia-Repräsentation. Personen ohne deutschsprachigen Artikel sind nicht Teil der Inhalts- und Pageview-Analyse. Diese Einschränkung wird in der Diskussion reflektiert.

