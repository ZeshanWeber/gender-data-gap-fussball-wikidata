"""02_create_sample.py

Erstellt aus den Wikidata-Kandidatenlisten eine geschlechterbalancierte Stichprobe.

Input:
- data/raw/wikidata_candidates_female.csv
- data/raw/wikidata_candidates_male.csv

Output:
- data/processed/sample_final.csv
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

# -----------------------------------------------------------------------------
# Einstellungen
# -----------------------------------------------------------------------------
PROJECT_ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = PROJECT_ROOT / "data" / "raw"
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

SAMPLE_SIZE_PER_GROUP = 100
RANDOM_SEED = 42

INPUTS = {
    "weiblich": RAW_DIR / "wikidata_candidates_female.csv",
    "männlich": RAW_DIR / "wikidata_candidates_male.csv",
}

OUTPUT = PROCESSED_DIR / "sample_final.csv"


def load_candidates(path: Path, gender_label: str) -> pd.DataFrame:
    """Lädt eine Kandidatenliste und prüft Mindestanforderungen."""
    if not path.exists():
        raise FileNotFoundError(
            f"Datei nicht gefunden: {path}. Bitte zuerst 01_get_wikidata_candidates.py ausführen."
        )

    df = pd.read_csv(path)
    if len(df) < SAMPLE_SIZE_PER_GROUP:
        raise ValueError(
            f"Für {gender_label} wurden nur {len(df)} Kandidat:innen gefunden. "
            f"Benötigt werden mindestens {SAMPLE_SIZE_PER_GROUP}."
        )

    df = df.copy()
    df["sample_gender"] = gender_label
    return df


def main() -> None:
    sampled_frames = []

    for gender_label, path in INPUTS.items():
        df = load_candidates(path, gender_label)
        sample = df.sample(n=SAMPLE_SIZE_PER_GROUP, random_state=RANDOM_SEED)
        sampled_frames.append(sample)
        print(f"Gezogen: {len(sample)} Personen für {gender_label}")

    sample_final = pd.concat(sampled_frames, ignore_index=True)
    sample_final = sample_final.sample(frac=1, random_state=RANDOM_SEED).reset_index(drop=True)

    sample_final.to_csv(OUTPUT, index=False)
    print(f"Gespeichert: {OUTPUT.relative_to(PROJECT_ROOT)} ({len(sample_final)} Zeilen)")


if __name__ == "__main__":
    main()
