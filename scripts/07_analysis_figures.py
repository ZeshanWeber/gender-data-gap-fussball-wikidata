"""07_analysis_figures.py

Analyse, Tabellen und Grafiken erstellen.

Input:
- data/processed/analysis_dataset.csv

Outputs:
- data/processed/summary_statistics.csv
- data/processed/hypothesis_summary.csv
- figures/fig_01_statement_count_by_gender.png
- figures/fig_02_sitelinks_by_gender.png
- figures/fig_03_pageviews_by_gender.png
- figures/fig_04_family_private_reference.png
- figures/fig_05_study_design.png
"""

from __future__ import annotations

import math
from typing import Dict, List

import matplotlib.pyplot as plt
import pandas as pd
from scipy import stats

from utils import DATA_PROCESSED, FIGURES, ensure_directories

GENDER_ORDER = ["weiblich", "männlich"]


def load_analysis_dataset() -> pd.DataFrame:
    """Lädt den finalen Analysedatensatz."""
    input_path = DATA_PROCESSED / "analysis_dataset.csv"
    if not input_path.exists():
        raise FileNotFoundError(f"Datei fehlt: {input_path}. Bitte zuerst 06_create_variables.py ausführen.")
    return pd.read_csv(input_path)


def create_summary_statistics(df: pd.DataFrame) -> pd.DataFrame:
    """Erstellt deskriptive Gruppenstatistiken."""
    summary = (
        df.groupby("gender")
        .agg(
            n=("qid", "count"),
            completeness_mean=("completeness_score", "mean"),
            completeness_median=("completeness_score", "median"),
            statement_count_mean=("statement_count", "mean"),
            statement_count_median=("statement_count", "median"),
            sitelink_count_mean=("sitelink_count", "mean"),
            sitelink_count_median=("sitelink_count", "median"),
            has_image_share=("has_image", "mean"),
            has_award_share=("has_award", "mean"),
            has_height_share=("has_height", "mean"),
            pageviews_mean=("pageviews_total_2025", "mean"),
            pageviews_median=("pageviews_total_2025", "median"),
            pageviews_log_mean=("pageviews_log", "mean"),
            family_private_share=("family_private_any", "mean"),
            private_section_share=("private_section", "mean"),
            family_terms_article_share=("family_terms_article", "mean"),
            wikidata_family_claim_share=("wikidata_family_claim", "mean"),
            article_available_share=("article_available", "mean"),
            pageviews_available_share=("pageviews_available", "mean"),
        )
        .reset_index()
    )
    return summary


def safe_mannwhitneyu(values_a, values_b) -> Dict[str, float]:
    """Berechnet Mann-Whitney-U-Test robust für zwei Gruppen."""
    a = pd.Series(values_a).dropna()
    b = pd.Series(values_b).dropna()
    if len(a) == 0 or len(b) == 0:
        return {"statistic": math.nan, "p_value": math.nan}
    result = stats.mannwhitneyu(a, b, alternative="two-sided")
    return {"statistic": float(result.statistic), "p_value": float(result.pvalue)}


def safe_chi2_for_binary(df: pd.DataFrame, variable: str) -> Dict[str, float]:
    """Berechnet Chi-Quadrat-Test für eine binäre Variable nach Geschlecht."""
    table = pd.crosstab(df["gender"], df[variable])
    if table.shape != (2, 2):
        return {"statistic": math.nan, "p_value": math.nan}
    result = stats.chi2_contingency(table)
    return {"statistic": float(result.statistic), "p_value": float(result.pvalue)}


def indicator_row(
    hypothesis: str,
    description: str,
    variable: str,
    female_value: float,
    male_value: float,
    test: str,
    test_statistic: float,
    p_value: float,
) -> Dict[str, object]:
    """Hilfsfunktion für Ergebnistabelle."""
    return {
        "hypothesis": hypothesis,
        "description": description,
        "indicator": variable,
        "female_value": female_value,
        "male_value": male_value,
        "difference_male_minus_female": male_value - female_value,
        "test": test,
        "test_statistic": test_statistic,
        "p_value": p_value,
    }


def create_hypothesis_summary(df: pd.DataFrame, summary: pd.DataFrame) -> pd.DataFrame:
    """Erstellt eine Ergebnistabelle zu H1-H3."""
    female = df[df["gender"] == "weiblich"]
    male = df[df["gender"] == "männlich"]
    s = summary.set_index("gender")

    rows: List[Dict[str, object]] = []

    # H1 wird präzisiert als Datenfülle in Wikidata. Der Basisindex wird ergänzend berichtet,
    # weil er wegen sehr vieler 100%-Werte nur begrenzt differenziert.
    for variable, label, female_col, male_col in [
        ("statement_count", "H1a: Männer-Einträge weisen mehr Wikidata-Statements auf.", "statement_count_median", "statement_count_median"),
        ("sitelink_count", "H1b: Männer-Einträge sind in mehr Wikimedia-Sprachversionen verlinkt.", "sitelink_count_median", "sitelink_count_median"),
        ("completeness_score", "H1c ergänzend: Männer-Einträge haben vollständigere Basisdaten.", "completeness_median", "completeness_median"),
    ]:
        test_result = safe_mannwhitneyu(female[variable], male[variable])
        rows.append(
            indicator_row(
                "H1",
                label,
                variable,
                float(s.loc["weiblich", female_col]),
                float(s.loc["männlich", male_col]),
                "Mann-Whitney-U",
                test_result["statistic"],
                test_result["p_value"],
            )
        )

    # H2: Pageviews als Sichtbarkeit auf dewiki.
    h2_test = safe_mannwhitneyu(female["pageviews_total_2025"], male["pageviews_total_2025"])
    rows.append(
        indicator_row(
            "H2",
            "Artikel zu Männern erhalten mehr Seitenaufrufe.",
            "pageviews_total_2025_median",
            float(s.loc["weiblich", "pageviews_median"]),
            float(s.loc["männlich", "pageviews_median"]),
            "Mann-Whitney-U",
            h2_test["statistic"],
            h2_test["p_value"],
        )
    )

    # H3: non-direktional formuliert, da die Richtung empirisch offen geprüft wird.
    h3_test = safe_chi2_for_binary(df, "family_private_any")
    rows.append(
        indicator_row(
            "H3",
            "Artikel unterscheiden sich im Anteil von Familien-/Privatbezug.",
            "family_private_any_share",
            float(s.loc["weiblich", "family_private_share"]),
            float(s.loc["männlich", "family_private_share"]),
            "Chi-Quadrat-Test",
            h3_test["statistic"],
            h3_test["p_value"],
        )
    )

    return pd.DataFrame(rows)


def plot_boxplot(df: pd.DataFrame, variable: str, ylabel: str, title: str, filename: str) -> None:
    """Erstellt einen einfachen Boxplot nach Geschlecht."""
    values = [df.loc[df["gender"] == gender, variable].dropna() for gender in GENDER_ORDER]

    plt.figure(figsize=(7, 5))
    plt.boxplot(values, tick_labels=GENDER_ORDER)
    plt.ylabel(ylabel)
    plt.xlabel("Geschlecht")
    plt.title(title)
    plt.tight_layout()
    plt.savefig(FIGURES / filename, dpi=300)
    plt.close()


def plot_family_private(summary: pd.DataFrame) -> None:
    """Grafik H3: Anteil Familien-/Privatbezug."""
    plot_df = summary.set_index("gender").loc[GENDER_ORDER].reset_index()

    plt.figure(figsize=(7, 5))
    plt.bar(plot_df["gender"], plot_df["family_private_share"] * 100)
    plt.ylim(0, 100)
    plt.ylabel("Anteil mit Familien-/Privatbezug (%)")
    plt.xlabel("Geschlecht")
    plt.title("Familien-/Privatbezug in Wikipedia/Wikidata")
    plt.tight_layout()
    plt.savefig(FIGURES / "fig_04_family_private_reference.png", dpi=300)
    plt.close()


def plot_study_design() -> None:
    """Erstellt eine einfache Flow-Grafik zum Untersuchungsdesign."""
    steps = [
        "Wikidata-Abfrage\nFußballspieler:innen mit dewiki-Artikel",
        "Balancierte Stichprobe\n100 Frauen + 100 Männer",
        "Wikidata-Variablen\nStatements, Sitelinks, Basisdaten",
        "Wikipedia/Pageviews\nText, Überschriften, Aufrufe 2025",
        "Analyse\nH1, H2, H3",
    ]

    plt.figure(figsize=(12, 3))
    ax = plt.gca()
    ax.axis("off")

    x_positions = [0.08, 0.29, 0.50, 0.71, 0.92]
    for i, (x, text) in enumerate(zip(x_positions, steps)):
        ax.text(
            x,
            0.5,
            text,
            ha="center",
            va="center",
            bbox={"boxstyle": "round,pad=0.4", "linewidth": 1, "facecolor": "white"},
            fontsize=9,
        )
        if i < len(x_positions) - 1:
            ax.annotate(
                "",
                xy=(x_positions[i + 1] - 0.09, 0.5),
                xytext=(x + 0.09, 0.5),
                arrowprops={"arrowstyle": "->", "linewidth": 1},
            )

    plt.title("Untersuchungsdesign")
    plt.tight_layout()
    plt.savefig(FIGURES / "fig_05_study_design.png", dpi=300)
    plt.close()


def main() -> None:
    ensure_directories()
    df = load_analysis_dataset()

    summary = create_summary_statistics(df)
    summary_path = DATA_PROCESSED / "summary_statistics.csv"
    summary.to_csv(summary_path, index=False, encoding="utf-8")

    hypothesis_summary = create_hypothesis_summary(df, summary)
    hypothesis_path = DATA_PROCESSED / "hypothesis_summary.csv"
    hypothesis_summary.to_csv(hypothesis_path, index=False, encoding="utf-8")

    plot_boxplot(
        df,
        "statement_count",
        "Anzahl Wikidata-Statements",
        "Wikidata-Datenfülle: Statements nach Geschlecht",
        "fig_01_statement_count_by_gender.png",
    )
    plot_boxplot(
        df,
        "sitelink_count",
        "Anzahl Sitelinks",
        "Wikimedia-Verlinkung: Sitelinks nach Geschlecht",
        "fig_02_sitelinks_by_gender.png",
    )
    plot_boxplot(
        df,
        "pageviews_log",
        "log(1 + Seitenaufrufe 2025)",
        "Wikipedia-Seitenaufrufe nach Geschlecht",
        "fig_03_pageviews_by_gender.png",
    )
    plot_family_private(summary)
    plot_study_design()

    print(f"Gespeichert: {summary_path}")
    print(f"Gespeichert: {hypothesis_path}")
    print(f"Grafiken gespeichert in: {FIGURES}")


if __name__ == "__main__":
    main()
