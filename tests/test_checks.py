"""Tests des vérifications, sans appel au modèle. Lancement : python -m pytest"""

import pytest

from src.checks import Verificateur
from src.data import charger, ventes_simples

FILTRES = {"annee": 2024, "arrondissement": 8, "type_bien": "Appartement", "pieces": None,
           "autre_condition": None}


@pytest.fixture(scope="module")
def donnees():
    df = charger()
    return df, Verificateur(df)


def bonne_reponse(df):
    a = ventes_simples(df, "Appartement")
    a = a[(a["annee"] == 2024) & (a["arrondissement"] == 8)]
    return {"valeur": float(a["prix_m2"].median()), "unite": "eur_m2", "statistique": "mediane",
            "ids_ventes": list(a.index), "filtres": dict(FILTRES)}, a


def test_bonne_reponse_acceptee(donnees):
    df, verif = donnees
    r, _ = bonne_reponse(df)
    assert verif.verifier(r) == []


def test_calcul_ligne_par_ligne_refuse(donnees):
    df, verif = donnees
    x = df[(df["type_local"] == "Appartement") & (df["annee"] == 2024)
           & (df["arrondissement"] == 8) & (df["nature_mutation"] == "Vente")]
    r = {"valeur": float((x["valeur_fonciere"] / x["surface_reelle_bati"]).median()),
         "unite": "eur_m2", "statistique": "mediane",
         "ids_ventes": list(x["id_mutation"]), "filtres": dict(FILTRES)}
    problemes = verif.verifier(r)
    assert any("plusieurs fois" in p for p in problemes)


def test_ventes_oubliees(donnees):
    df, verif = donnees
    r, a = bonne_reponse(df)
    r["ids_ventes"] = list(a.index[:-5])
    r["valeur"] = float(a["prix_m2"].iloc[:-5].median())
    assert any("oubliées" in p for p in verif.verifier(r))


def test_autre_condition_pas_de_controle_des_oublis(donnees):
    df, verif = donnees
    r, a = bonne_reponse(df)
    a = a[a["surface_reelle_bati"] > 100]
    r.update(valeur=float(a["prix_m2"].median()), ids_ventes=list(a.index))
    r["filtres"]["autre_condition"] = "surface > 100 m²"
    assert verif.verifier(r) == []


def test_valeur_qui_ne_correspond_pas(donnees):
    df, verif = donnees
    r, a = bonne_reponse(df)
    r["valeur"] = float(a["prix_m2"].mean())  # moyenne annoncée comme médiane
    assert any("recalculant" in p for p in verif.verifier(r))


def test_mauvais_arrondissement(donnees):
    df, verif = donnees
    r, _ = bonne_reponse(df)
    r["filtres"]["arrondissement"] = 9
    assert any("arrondissement" in p for p in verif.verifier(r))


def test_nombre_incoherent(donnees):
    df, verif = donnees
    r, a = bonne_reponse(df)
    r.update(valeur=len(a) + 3, unite="nombre", statistique="nombre")
    assert any("nombre de ventes listées" in p for p in verif.verifier(r))


def test_zero_pourcent_suspect(donnees):
    df, verif = donnees
    r, _ = bonne_reponse(df)
    r.update(valeur=0.0, unite="pourcent", statistique="autre")
    assert any("0 %" in p for p in verif.verifier(r))
