"""06_create_variables.py

Bildet Analysevariablen und erstellt den finalen Datensatz.

Inputs:
- data/processed/sample_final.csv
- data/raw/wikidata_variables_raw.csv
- data/raw/wikipedia_articles_raw.csv
- data/raw/pageviews_raw.csv

Output:
- data/processed/analysis_dataset.csv
"""

from __future__ import annotations

import re
from pathlib import Path

import numpy as np
import pandas as pd

from utils import DATA_PROCESSED, DATA_RAW, ensure_directories, normalize_bool_columns

COMPLETENESS_COLUMNS = [
    "has_birth_date",
    "has_birth_place",
    "has_citizenship",
    "has_position",
    "has_team",
]

WIKIDATA_BOOL_COLUMNS = [
    *COMPLETENESS_COLUMNS,
    "has_image",
    "has_award",
    "has_height",
    "has_spouse",
    "has_child",
    "has_unmarried_partner",
]

PRIVATE_SECTION_TERMS = [
    "privates",
    "privatleben",
    "persönliches",
    "persoenliches",
    "familie",
    "familie und privates",
    "privat",
]

# Strengere Suchliste für H3.
# Bewusst NICHT enthalten: "Freund"/"Freundin" und generisch "Partner",
# weil die Kontextprüfung gezeigt hat, dass diese Begriffe häufig falsche Treffer erzeugen
# können (z. B. Freund als Bekannter oder Partner als geschäftlicher/sportlicher Partner).
FAMILY_TERM_PATTERN = re.compile(
    r"\b("
    r"familie|familien|kinder|tochter|töchter|sohn|söhne|"
    r"mutter|vater|eltern|schwester|bruder|geschwister|"
    r"verheiratet|heiratete|ehefrau|ehemann|ehepartner|ehepartnerin|"
    r"partnerin|lebensgefährtin|lebensgefährte"
    r")\b",
    flags=re.IGNORECASE,
)

PAGEVIEW_COLUMNS = [
    "qid",
    "dewiki_title",
    "pageviews_total_2025",
    "pageviews_monthly_mean_2025",
    "pageviews_months_available",
    "pageviews_available",
    "pageviews_status",
]

ARTICLE_COLUMNS = [
    "qid",
    "dewiki_title",
    "retrieved_title",
    "article_text",
    "article_length_chars",
    "section_headings",
    "article_available",
    "article_status",
]


def read_required_csv(path: Path) -> pd.DataFrame:
    """Lädt eine CSV-Datei mit verständlicher Fehlermeldung, wenn sie fehlt."""
    if not path.exists():
        raise FileNotFoundError(f"Datei fehlt: {path}")
    return pd.read_csv(path)


def has_private_section(section_headings: str) -> int:
    """Prüft, ob Abschnittsüberschriften auf Privat-/Familienbezug hindeuten."""
    if pd.isna(section_headings) or not str(section_headings).strip():
        return 0
    headings = [heading.strip().casefold() for heading in str(section_headings).split("||")]
    for heading in headings:
        if heading in PRIVATE_SECTION_TERMS:
            return 1
        if any(term in heading for term in ["privat", "familie", "persönlich", "persoenlich"]):
            return 1
    return 0


def first_family_term(text: str) -> str:
    """Gibt den ersten Familien-/Privatbegriff zurück oder leeren String."""
    if pd.isna(text) or not str(text).strip():
        return ""
    match = FAMILY_TERM_PATTERN.search(str(text))
    return match.group(0) if match else ""


def has_family_terms(text: str) -> int:
    """Prüft, ob der Artikeltext Familien-/Beziehungsbegriffe enthält."""
    return int(first_family_term(text) != "")


def keep_existing_columns(df: pd.DataFrame, columns: list[str]) -> pd.DataFrame:
    """Gibt nur vorhandene Spalten zurück."""
    return df[[col for col in columns if col in df.columns]].copy()


def create_analysis_dataset() -> pd.DataFrame:
    """Führt Datenquellen zusammen und erstellt Variablen für H1-H3."""
    sample = read_required_csv(DATA_PROCESSED / "sample_final.csv")
    wikidata_variables = read_required_csv(DATA_RAW / "wikidata_variables_raw.csv")
    articles = keep_existing_columns(read_required_csv(DATA_RAW / "wikipedia_articles_raw.csv"), ARTICLE_COLUMNS)
    pageviews = keep_existing_columns(read_required_csv(DATA_RAW / "pageviews_raw.csv"), PAGEVIEW_COLUMNS)

    sample = sample.copy()
    # Für die Auswertung nutzen wir die bewusst gesetzte Stichprobengruppe.
    if "sample_gender" in sample.columns:
        sample["gender"] = sample["sample_gender"]
    if "wikidata_url" not in sample.columns and "qid" in sample.columns:
        sample["wikidata_url"] = sample["qid"].apply(lambda qid: f"https://www.wikidata.org/wiki/{qid}")

    # Eine Zeile pro Person sicherstellen.
    sample = sample.drop_duplicates(subset=["qid", "dewiki_title"]).reset_index(drop=True)
    wikidata_variables = wikidata_variables.drop_duplicates(subset=["qid"]).reset_index(drop=True)
    articles = articles.drop_duplicates(subset=["qid", "dewiki_title"]).reset_index(drop=True)
    pageviews = pageviews.drop_duplicates(subset=["qid", "dewiki_title"]).reset_index(drop=True)

    df = sample.merge(wikidata_variables, on="qid", how="left")
    df = df.merge(articles, on=["qid", "dewiki_title"], how="left")
    df = df.merge(pageviews, on=["qid", "dewiki_title"], how="left")

    df = normalize_bool_columns(df, WIKIDATA_BOOL_COLUMNS)

    numeric_defaults = {
        "statement_count": 0,
        "sitelink_count": 0,
        "article_length_chars": 0,
        "article_available": 0,
        "pageviews_total_2025": 0,
        "pageviews_monthly_mean_2025": 0.0,
        "pageviews_months_available": 0,
        "pageviews_available": 0,
    }
    for col, default in numeric_defaults.items():
        if col not in df.columns:
            df[col] = default
        df[col] = pd.to_numeric(df[col], errors="coerce").fillna(default)

    df["article_available"] = df["article_available"].astype(int)
    df["pageviews_available"] = df["pageviews_available"].astype(int)
    df["pageviews_months_available"] = df["pageviews_months_available"].astype(int)

    # H1: Wikidata-Vollständigkeit/Datenfülle
    # Der Basisindex misst nur erwartbare Kerndaten. Zusätzlich werden statement_count und
    # sitelink_count ausgewertet, weil der Basisindex in der Stichprobe einen Deckeneffekt zeigt.
    df["completeness_raw"] = df[COMPLETENESS_COLUMNS].sum(axis=1)
    df["completeness_score"] = df["completeness_raw"] / len(COMPLETENESS_COLUMNS) * 100
    df["statement_count_log"] = np.log1p(df["statement_count"])
    df["sitelink_count_log"] = np.log1p(df["sitelink_count"])

    # H2: Sichtbarkeit über Pageviews
    df["pageviews_log"] = np.log1p(df["pageviews_total_2025"])

    # H3: Familien-/Privatbezug
    for col in ["section_headings", "article_text", "article_status", "pageviews_status"]:
        if col not in df.columns:
            df[col] = ""
        df[col] = df[col].fillna("")

    df["private_section"] = df["section_headings"].apply(has_private_section).astype(int)
    df["family_term_first_match"] = df["article_text"].apply(first_family_term)
    df["family_terms_article"] = (df["family_term_first_match"] != "").astype(int)
    df["family_private_article"] = (
        (df["private_section"] == 1) | (df["family_terms_article"] == 1)
    ).astype(int)
    df["wikidata_family_claim"] = (
        (df["has_spouse"] == 1) | (df["has_child"] == 1) | (df["has_unmarried_partner"] == 1)
    ).astype(int)
    df["family_private_any"] = (
        (df["family_private_article"] == 1) | (df["wikidata_family_claim"] == 1)
    ).astype(int)

    preferred_columns = [
        "qid",
        "wikidata_url",
        "name",
        "gender",
        "sample_gender",
        "gender_qid",
        "dewiki_title",
        "dewiki_url",
        "retrieved_title",
        "has_birth_date",
        "has_birth_place",
        "has_citizenship",
        "has_position",
        "has_team",
        "completeness_raw",
        "completeness_score",
        "has_image",
        "has_award",
        "has_height",
        "statement_count",
        "statement_count_log",
        "sitelink_count",
        "sitelink_count_log",
        "article_available",
        "article_status",
        "article_length_chars",
        "section_headings",
        "pageviews_available",
        "pageviews_status",
        "wikidata_variables_status",
        "pageviews_total_2025",
        "pageviews_monthly_mean_2025",
        "pageviews_months_available",
        "pageviews_log",
        "private_section",
        "family_terms_article",
        "family_term_first_match",
        "family_private_article",
        "has_spouse",
        "has_child",
        "has_unmarried_partner",
        "wikidata_family_claim",
        "family_private_any",
        "article_text",
    ]
    remaining_columns = [col for col in df.columns if col not in preferred_columns]
    df = df[[col for col in preferred_columns if col in df.columns] + remaining_columns]

    return df


def main() -> None:
    ensure_directories()
    df = create_analysis_dataset()
    output_path = DATA_PROCESSED / "analysis_dataset.csv"
    df.to_csv(output_path, index=False, encoding="utf-8")
    print(f"Gespeichert: {output_path} ({len(df)} Zeilen)")


if __name__ == "__main__":
    main()
