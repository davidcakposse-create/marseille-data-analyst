"""Données DVF de Marseille : chargement, description pour le modèle et définitions communes."""

from pathlib import Path

import pandas as pd

RACINE = Path(__file__).resolve().parents[1]
FICHIER = RACINE / "data" / "raw" / "marseille.parquet"

DESCRIPTION = {
    "id_mutation": "identifiant de la vente",
    "date_mutation": "date de la vente",
    "annee": "année de la vente",
    "nature_mutation": "type d'opération : Vente, Vente en l'état futur d'achèvement, Echange, Adjudication...",
    "valeur_fonciere": "prix de la vente en euros",
    "arrondissement": "arrondissement de Marseille (1 à 16)",
    "type_local": "Appartement, Maison, Dépendance, Local industriel. commercial ou assimilé, ou vide",
    "surface_reelle_bati": "surface bâtie du bien en m²",
    "nombre_pieces_principales": "nombre de pièces principales du bien",
    "surface_terrain": "surface du terrain en m²",
    "adresse_nom_voie": "nom de la rue",
    "longitude": "longitude",
    "latitude": "latitude",
}

# Mêmes définitions pour tous les systèmes comparés et pour les réponses de référence.
DEFINITIONS = """\
- Sauf mention contraire, une vente est une opération dont nature_mutation vaut 'Vente'.
- Vente d'un appartement (ou d'une maison) : vente qui comprend exactement un bien de ce type
  et aucun autre appartement, maison ou local commercial. Les dépendances (caves, parkings)
  et les terrains sont permis. On ne garde que les ventes dont le prix est renseigné et dont
  la surface du bien est supérieure à 0.
- Prix au m² : valeur_fonciere divisée par surface_reelle_bati du bien.
- Pour l'année et l'arrondissement, utiliser les colonnes annee et arrondissement.
  Pour une vente d'un appartement ou d'une maison, ce sont ceux de la ligne du bien vendu."""

PRINCIPAUX = ["Appartement", "Maison", "Local industriel. commercial ou assimilé"]


def charger():
    if not FICHIER.exists():
        raise FileNotFoundError("Données absentes : lancer python -m src.prepare_data (voir data/README.md).")
    return pd.read_parquet(FICHIER)


def schema(df, n_exemples=5):
    """Texte qui décrit les colonnes, leur type et quelques lignes, pour le prompt."""
    lignes = [f"- {c} ({df[c].dtype}) : {DESCRIPTION.get(c, '')}" for c in df.columns]
    exemples = df.sample(n_exemples, random_state=0).to_string(index=False)
    return ("Colonnes du DataFrame df :\n" + "\n".join(lignes)
            + f"\n\n{len(df)} lignes. Exemples :\n{exemples}")


def ventes_simples(df, type_bien):
    """Ventes d'un seul appartement (ou d'une seule maison), au sens des définitions.

    Renvoie une ligne par vente, indexée par id_mutation.
    """
    ventes = df[df["nature_mutation"] == "Vente"]
    principaux = ventes[ventes["type_local"].isin(PRINCIPAUX)]
    compte = (principaux.assign(cible=principaux["type_local"].eq(type_bien))
              .groupby("id_mutation")["cible"].agg(["size", "sum"]))
    ids = compte.index[(compte["size"] == 1) & (compte["sum"] == 1)]

    biens = principaux[principaux["id_mutation"].isin(ids)].set_index("id_mutation")
    biens = biens[biens["valeur_fonciere"].notna() & (biens["surface_reelle_bati"] > 0)]

    avec_dependance = set(ventes.loc[ventes["type_local"].eq("Dépendance"), "id_mutation"])
    biens = biens.assign(prix_m2=biens["valeur_fonciere"] / biens["surface_reelle_bati"],
                         dependance=biens.index.isin(avec_dependance))
    return biens[["annee", "arrondissement", "valeur_fonciere", "surface_reelle_bati",
                  "nombre_pieces_principales", "prix_m2", "dependance"]]
