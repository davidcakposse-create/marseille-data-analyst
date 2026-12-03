"""Questions d'évaluation et calcul des réponses de référence.

Les références sont calculées ici, à la main, avec les définitions de src/data.py.
Elles sont fixées avant de lancer les systèmes.
- dev : questions pour mettre au point le prompt et les vérifications ;
- test1 : premier jeu de test. Après ce test, les vérifications ont été améliorées
  en regardant les erreurs : ce jeu n'est donc plus « jamais vu » ;
- test2 : nouvelles questions, écrites après ces changements, pour la comparaison finale.
"""

from src.data import ventes_simples


def _apparts(df):
    return ventes_simples(df, "Appartement")


def _maisons(df):
    return ventes_simples(df, "Maison")


def _ventes(df, nature="Vente"):
    """Une ligne par vente (id_mutation) pour une nature d'opération."""
    v = df[df["nature_mutation"] == nature]
    return v.groupby("id_mutation")[["annee", "valeur_fonciere"]].first()


def _med_m2(t, annee, arr=None):
    t = t[t["annee"] == annee]
    if arr is not None:
        t = t[t["arrondissement"] == arr]
    return t["prix_m2"].median()


def ref_d1(df):
    return _med_m2(_apparts(df), 2024, 8)


def ref_d2(df):
    a = _apparts(df)
    return len(a[(a["annee"] == 2022) & (a["arrondissement"] == 6)])


def ref_d3(df):
    a = _apparts(df)
    a = a[(a["annee"] == 2024) & (a["arrondissement"] == 5) & (a["nombre_pieces_principales"] == 3)]
    return a["surface_reelle_bati"].median()


def ref_t1(df):
    return _med_m2(_apparts(df), 2023, 1)


def ref_t2(df):
    return _med_m2(_maisons(df), 2025, 9)


def ref_t3(df):
    a = _apparts(df)
    return (_med_m2(a, 2025) / _med_m2(a, 2021) - 1) * 100


def ref_t4(df):
    a = _apparts(df)
    return _med_m2(a, 2024, 8) - _med_m2(a, 2024, 3)


def ref_t5(df):
    a = _apparts(df)
    return int(a[a["annee"] == 2025].groupby("arrondissement")["prix_m2"].median().idxmax())


def ref_t6(df):
    m = _maisons(df)
    return len(m[m["annee"] == 2023])


def ref_t7(df):
    m = _maisons(df)
    m = m[(m["annee"] == 2023) & (m["arrondissement"] == 12)]
    return m["valeur_fonciere"].median()


def ref_t8(df):
    a = _apparts(df)
    a = a[(a["annee"] == 2023) & (a["arrondissement"] == 4) & (a["nombre_pieces_principales"] == 2)]
    return a["prix_m2"].mean()


def ref_t9(df):
    a = _apparts(df)
    return a.loc[a["annee"] == 2024, "dependance"].mean() * 100


def ref_t10(df):
    v = _ventes(df)
    return int(((v["annee"] == 2025) & (v["valeur_fonciere"] > 1_000_000)).sum())


def ref_t11(df):
    v = _ventes(df, "Vente en l'état futur d'achèvement")
    return int((v["annee"] == 2024).sum())


def ref_t12(df):
    v = _ventes(df)
    return int((v["annee"] == 2025).sum())


def ref_n1(df):
    return _med_m2(_apparts(df), 2022, 13)


def ref_n2(df):
    a = _apparts(df)
    return len(a[(a["annee"] == 2025) & (a["arrondissement"] == 7) & (a["nombre_pieces_principales"] == 4)])


def ref_n3(df):
    a = _apparts(df)
    a = a[(a["annee"] == 2021) & (a["arrondissement"] == 3) & (a["nombre_pieces_principales"] == 2)]
    return a["valeur_fonciere"].median()


def ref_n4(df):
    m = _maisons(df)
    return m.loc[(m["annee"] == 2024) & (m["arrondissement"] == 11), "surface_reelle_bati"].median()


def ref_n5(df):
    a = _apparts(df)
    return int(a[a["annee"] == 2023]["arrondissement"].value_counts().idxmax())


def ref_n6(df):
    m = _maisons(df)
    return m.loc[m["annee"] == 2022, "dependance"].mean() * 100


def ref_n7(df):
    v = _ventes(df, "Adjudication")
    return len(v)


def ref_n8(df):
    m = _maisons(df)
    return (_med_m2(m, 2024) / _med_m2(m, 2022) - 1) * 100


def ref_n9(df):
    a = _apparts(df)
    return a.loc[(a["annee"] == 2025) & (a["arrondissement"] == 6), "prix_m2"].mean()


def ref_n10(df):
    a = _apparts(df)
    return _med_m2(a, 2023, 7) - _med_m2(a, 2023, 15)


QUESTIONS = [
    ("D1", "dev", "Quel est le prix médian au m² des appartements vendus dans le 8e arrondissement en 2024 ?", ref_d1),
    ("D2", "dev", "Combien d'appartements ont été vendus dans le 6e arrondissement en 2022 ?", ref_d2),
    ("D3", "dev", "Quelle est la surface médiane des appartements de 3 pièces vendus dans le 5e arrondissement en 2024 ?", ref_d3),
    ("T1", "test1", "Quel est le prix médian au m² des appartements vendus dans le 1er arrondissement en 2023 ?", ref_t1),
    ("T2", "test1", "Quel est le prix médian au m² des maisons vendues dans le 9e arrondissement en 2025 ?", ref_t2),
    ("T3", "test1", "De combien de pourcents le prix médian au m² des appartements à Marseille a-t-il évolué entre 2021 et 2025 ?", ref_t3),
    ("T4", "test1", "En 2024, quel est l'écart en euros entre le prix médian au m² des appartements du 8e arrondissement et celui du 3e (8e moins 3e) ?", ref_t4),
    ("T5", "test1", "Quel arrondissement a le prix médian au m² des appartements le plus élevé en 2025 ?", ref_t5),
    ("T6", "test1", "Combien de maisons ont été vendues à Marseille en 2023 ?", ref_t6),
    ("T7", "test1", "Quel est le prix médian des maisons vendues dans le 12e arrondissement en 2023 ?", ref_t7),
    ("T8", "test1", "Quel est le prix moyen au m² des appartements de 2 pièces vendus dans le 4e arrondissement en 2023 ?", ref_t8),
    ("T9", "test1", "Quelle part (en %) des ventes d'appartements de 2024 à Marseille comprend au moins une dépendance (cave, parking) ?", ref_t9),
    ("T10", "test1", "Combien de ventes ont dépassé 1 million d'euros à Marseille en 2025 ?", ref_t10),
    ("T11", "test1", "Combien de ventes en l'état futur d'achèvement (VEFA) ont eu lieu à Marseille en 2024 ?", ref_t11),
    ("T12", "test1", "Combien de ventes ont eu lieu à Marseille en 2025 ?", ref_t12),
    ("N1", "test2", "Quel est le prix médian au m² des appartements vendus dans le 13e arrondissement en 2022 ?", ref_n1),
    ("N2", "test2", "Combien d'appartements de 4 pièces ont été vendus dans le 7e arrondissement en 2025 ?", ref_n2),
    ("N3", "test2", "Quel est le prix médian des appartements de 2 pièces vendus dans le 3e arrondissement en 2021 ?", ref_n3),
    ("N4", "test2", "Quelle est la surface médiane des maisons vendues dans le 11e arrondissement en 2024 ?", ref_n4),
    ("N5", "test2", "Dans quel arrondissement a-t-on vendu le plus d'appartements en 2023 ?", ref_n5),
    ("N6", "test2", "Quelle part (en %) des ventes de maisons de 2022 à Marseille comprend au moins une dépendance ?", ref_n6),
    ("N7", "test2", "Combien de ventes par adjudication ont eu lieu à Marseille entre 2021 et 2025 ?", ref_n7),
    ("N8", "test2", "De combien de pourcents le prix médian au m² des maisons à Marseille a-t-il évolué entre 2022 et 2024 ?", ref_n8),
    ("N9", "test2", "Quel est le prix moyen au m² des appartements vendus dans le 6e arrondissement en 2025 ?", ref_n9),
    ("N10", "test2", "En 2023, quel est l'écart en euros entre le prix médian au m² des appartements du 7e arrondissement et celui du 15e (7e moins 15e) ?", ref_n10),
]


def est_correct(valeur, reference):
    """Tolérance : exact pour les entiers, 0,1 point pour les petits nombres, 0,5 % sinon."""
    if not isinstance(valeur, (int, float)) or isinstance(valeur, bool):
        return False
    if isinstance(reference, int):
        return round(valeur) == reference
    return abs(valeur - reference) <= max(0.1, 0.005 * abs(reference))
