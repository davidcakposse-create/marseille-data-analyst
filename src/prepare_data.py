"""Prépare les données : garde Marseille et les colonnes utiles, puis enregistre en parquet.

Lancement : python -m src.prepare_data
"""

import glob

import pandas as pd

from src.data import FICHIER, RACINE

COLONNES = [
    "id_mutation", "date_mutation", "nature_mutation", "valeur_fonciere",
    "code_commune", "type_local", "surface_reelle_bati", "nombre_pieces_principales",
    "surface_terrain", "adresse_nom_voie", "longitude", "latitude",
]
NUMERIQUES = ["valeur_fonciere", "surface_reelle_bati", "nombre_pieces_principales",
              "surface_terrain", "longitude", "latitude"]


def main():
    fichiers = sorted(glob.glob(str(RACINE / "data" / "raw" / "dvf_13_*.csv.gz")))
    if not fichiers:
        raise SystemExit("Aucun fichier DVF dans data/raw. Voir data/README.md.")
    morceaux = []
    for f in fichiers:
        df = pd.read_csv(f, dtype=str, usecols=COLONNES, encoding="utf-8")
        # Marseille : codes commune 13201 (1er) à 13216 (16e)
        morceaux.append(df[df["code_commune"].str.match(r"^132(0[1-9]|1[0-6])$", na=False)])
    df = pd.concat(morceaux, ignore_index=True)

    for c in NUMERIQUES:
        df[c] = pd.to_numeric(df[c], errors="coerce")
    df["date_mutation"] = pd.to_datetime(df["date_mutation"])
    df["annee"] = df["date_mutation"].dt.year
    df["arrondissement"] = df["code_commune"].astype(int) - 13200
    df = df.drop(columns="code_commune")

    df.to_parquet(FICHIER, index=False)
    print(f"{len(df)} lignes, {df['id_mutation'].nunique()} ventes -> {FICHIER}")


if __name__ == "__main__":
    main()
