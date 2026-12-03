"""La boucle : le modèle écrit le code, on l'exécute, on vérifie, il corrige si besoin."""

import time

from src.data import DEFINITIONS
from src.llm import ask_json
from src.runner import executer

PROMPT = """Tu es data scientist. Tu travailles sur les ventes immobilières de Marseille \
(DVF, 2021 à 2025), déjà chargées dans un DataFrame pandas `df`.

{schema}

Définitions à respecter :
{definitions}

Question : {question}

Écris une fonction Python `analyse(df)` qui répond à la question. Elle renvoie un dict :
{{"valeur": un nombre,
  "unite": "eur_m2", "eur", "m2", "nombre", "pourcent" ou "arrondissement",
  "statistique": "mediane", "moyenne", "nombre" ou "autre" (écart, évolution, part, classement...),
  "ids_ventes": la liste de toutes les ventes (id_mutation) utilisées pour le calcul,
  "filtres": {{"annee": entier, liste ou null,
              "arrondissement": entier, liste ou null,
              "type_bien": "Appartement", "Maison" ou null,
              "pieces": nombre de pièces (entier, liste ou null),
              "autre_condition": null, sauf si la question ajoute une condition qui n'est ni
                                 dans les définitions ni dans les filtres ci-dessus
                                 (exemple : "surface > 100 m²")}}}}
Utilise seulement pandas et numpy. Ne lis aucun fichier : df est déjà chargé.
df fait environ 200 000 lignes : utilise des opérations vectorisées, pas de apply ni de lambda.
Par exemple, pour compter les appartements de chaque vente :
df.assign(est_appart=df["type_local"].eq("Appartement")).groupby("id_mutation")["est_appart"].sum()
{retour}
Réponds en JSON : {{"code": "le code Python", "explication": "une phrase sur la méthode"}}"""

RETOUR = """
Ta tentative précédente a échoué. Code précédent :
{code}

Problèmes détectés :
{problemes}

Corrige le code."""


def _somme(valeurs):
    """Somme des tokens ; inconnue (None) si un seul appel est inconnu."""
    return None if any(v is None for v in valeurs) else sum(valeurs)


def repondre(question, schema, verificateur, max_tentatives=3):
    """Lance la boucle et renvoie le résultat final avec la trace de chaque tentative."""
    debut = time.perf_counter()
    trace = []
    retour = ""
    resultat = None

    for n in range(1, max_tentatives + 1):
        appel = ask_json(PROMPT.format(schema=schema, definitions=DEFINITIONS,
                                       question=question, retour=retour))
        data = appel["data"] if isinstance(appel["data"], dict) else {}
        code = data.get("code", "")

        if not code:
            execution = {"ok": False, "erreur": "Réponse du modèle sans code JSON valide.", "duree_s": 0}
        else:
            execution = executer(code)
        if execution["ok"]:
            resultat = execution["resultat"]
            problemes = verificateur.verifier(resultat)
        else:
            resultat = None
            problemes = ["Erreur à l'exécution :\n" + execution["erreur"]]

        trace.append({"tentative": n, "code": code, "explication": data.get("explication"),
                      "resultat": _resume(resultat), "problemes": problemes,
                      "duree_modele_s": appel["duree_s"], "duree_execution_s": execution["duree_s"],
                      "tokens_entree": appel["tokens_entree"], "tokens_sortie": appel["tokens_sortie"]})
        if not problemes:
            break
        retour = RETOUR.format(code=code, problemes="\n".join(f"- {p}" for p in problemes))

    return {
        "statut": "vérifié" if not problemes else "échec",
        "resultat": resultat,
        "tentatives": len(trace),
        "duree_s": time.perf_counter() - debut,
        "tokens_entree": _somme([t["tokens_entree"] for t in trace]),
        "tokens_sortie": _somme([t["tokens_sortie"] for t in trace]),
        "trace": trace,
    }


def _resume(resultat):
    """Pour la trace : on ne garde pas toute la liste des ids, seulement sa taille."""
    if not isinstance(resultat, dict):
        return resultat
    r = dict(resultat)
    if isinstance(r.get("ids_ventes"), list):
        ids = r.pop("ids_ventes")
        r["nb_ids"] = len(ids)
        r["nb_ids_distincts"] = len(set(map(str, ids)))
    return r
