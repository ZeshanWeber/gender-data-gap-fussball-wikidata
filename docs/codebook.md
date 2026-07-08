# Codebook

Dieses Codebook beschreibt die wichtigsten Variablen in `data/processed/analysis_dataset.csv`.

## Identifikation und Stichprobe

| Variable | Beschreibung | Werte/Format |
|---|---|---|
| `qid` | Wikidata-ID der Person | z. B. `Q1924` |
| `wikidata_url` | Link zum Wikidata-Eintrag | URL |
| `name` | Name aus dem deutschsprachigen Wikipedia-Titel bzw. aus der Kandidatenliste | Text |
| `gender` | Geschlechtergruppe für die Auswertung | `weiblich`, `männlich` |
| `sample_gender` | Geschlechtergruppe der balancierten Stichprobe | `weiblich`, `männlich` |
| `gender_qid` | Wikidata-ID des Geschlechtseintrags | `Q6581072`, `Q6581097` |
| `dewiki_title` | Titel des deutschsprachigen Wikipedia-Artikels laut Wikidata | Text |
| `dewiki_url` | URL des deutschsprachigen Wikipedia-Artikels laut Wikidata | URL |
| `retrieved_title` | Titel nach Abruf über die Wikipedia-API | Text |

## H1: Wikidata-Datenfülle und Verlinkung

Die Hauptindikatoren für H1 sind `statement_count` und `sitelink_count`.

| Variable | Beschreibung | Werte/Format |
|---|---|---|
| `statement_count` | Anzahl aller Wikidata-Statements zum Eintrag | Zahl |
| `sitelink_count` | Anzahl der Wikimedia-Sitelinks, also Verlinkungen zu Wikimedia-Projekten/Sprachversionen | Zahl |
| `has_image` | Bild vorhanden, Wikidata-Property P18 | 0/1 |
| `has_award` | Auszeichnung vorhanden, Wikidata-Property P166 | 0/1 |
| `has_height` | Körpergröße vorhanden, Wikidata-Property P2048 | 0/1 |
| `wikidata_variables_status` | Status des Abrufs der Wikidata-Detailvariablen | Text |

Ergänzend wird ein Basis-Vollständigkeitsindex berechnet. Dieser Index misst nur, ob fünf grundlegende Informationen vorhanden sind. In den finalen Daten liegt hier ein Deckeneffekt vor, da fast alle Einträge 100 Punkte erreichen.

| Variable | Wikidata-Property | Beschreibung | Codierung |
|---|---:|---|---:|
| `has_birth_date` | P569 | Geburtsdatum vorhanden | 0/1 |
| `has_birth_place` | P19 | Geburtsort vorhanden | 0/1 |
| `has_citizenship` | P27 | Staatsangehörigkeit vorhanden | 0/1 |
| `has_position` | P413 | Spielposition vorhanden | 0/1 |
| `has_team` | P54 | Team/Verein vorhanden | 0/1 |
| `completeness_raw` | — | Summe der fünf Basisvariablen | 0–5 |
| `completeness_score` | — | Vollständigkeitsindex | 0–100 |

Berechnung:

```text
completeness_score = (has_birth_date + has_birth_place + has_citizenship + has_position + has_team) / 5 * 100
```

## H2: Wikipedia-Sichtbarkeit

| Variable | Beschreibung | Werte/Format |
|---|---|---|
| `pageviews_total_2025` | Summe der Seitenaufrufe im Jahr 2025 | Zahl |
| `pageviews_monthly_mean_2025` | Durchschnittliche monatliche Seitenaufrufe 2025 | Zahl |
| `pageviews_months_available` | Anzahl verfügbarer Monatswerte | 0–12 |
| `pageviews_available` | Pageviews konnten abgerufen werden | 0/1 |
| `pageviews_status` | Status oder Fehlerhinweis beim Pageview-Abruf | Text |
| `pageviews_log` | Log-transformierte Seitenaufrufe | `log(1 + pageviews_total_2025)` |

Zusätzlich speichert `data/raw/pageviews_monthly_raw.csv` die monatlichen Einzelwerte.

## H3: Familien-/Privatbezug

Familien-/Privatbezug wird binär codiert. Die finale Suchliste wurde nach einer Kontextprüfung geschärft. Mehrdeutige Begriffe wie `Freund`, `Freundin` und generisch `Partner` wurden entfernt, da sie häufig nicht auf Familie oder Privatleben verweisen.

| Variable | Beschreibung | Codierung |
|---|---|---:|
| `private_section` | Abschnittsüberschrift mit Privat-/Familienbezug vorhanden | 0/1 |
| `family_terms_article` | Familien- oder Beziehungsbegriffe im Artikeltext vorhanden | 0/1 |
| `family_private_article` | Mindestens ein Familien-/Privatbezug im Artikeltext oder in Überschriften | 0/1 |
| `has_spouse` | Wikidata-Angabe zu Ehepartner:in vorhanden, P26 | 0/1 |
| `has_child` | Wikidata-Angabe zu Kind vorhanden, P40 | 0/1 |
| `has_unmarried_partner` | Wikidata-Angabe zu unverheirateter Partner:in vorhanden, P451 | 0/1 |
| `wikidata_family_claim` | Mindestens eine strukturierte Familien-/Beziehungsangabe in Wikidata vorhanden | 0/1 |
| `family_private_any` | Familien-/Privatbezug insgesamt vorhanden | 0/1 |

Berechnung:

```text
family_private_any = 1,
wenn private_section = 1
oder family_terms_article = 1
oder wikidata_family_claim = 1
```

## Artikeltext und Qualitätskontrolle

| Variable | Beschreibung | Werte/Format |
|---|---|---|
| `article_available` | Artikeltext konnte über die Wikipedia-API abgerufen werden | 0/1 |
| `article_status` | Status oder Fehlerhinweis beim Artikelabruf | Text |
| `article_length_chars` | Länge des bereinigten Artikeltexts in Zeichen | Zahl |
| `section_headings` | Abschnittsüberschriften, getrennt durch `||` | Text |
| `article_text` | Bereinigter Artikeltext | Text |

`article_length_chars` wird nicht als Hauptvariable verwendet, kann aber zur Beschreibung und Qualitätskontrolle genutzt werden.
