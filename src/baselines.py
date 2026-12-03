"""Baselines pour la comparaison.

1. llm_seul : le modèle répond directement, sans données ni code.
2. un_coup : le modèle écrit le code une seule fois, sans vérification ni correction
   (c'est la boucle limitée à 1 tentative ; voir evaluate.py).
"""

import time

from src.data import DEFINITIONS
from src.llm import ask_json

PROMPT_SEUL = """Tu connais le marché immobilier de Marseille (données DVF, 2021 à 2025).

Définitions à respecter :
{definitions}

Question : {question}

Réponds en JSON : {{"valeur": un nombre, "explication": "une phrase"}}"""


def llm_seul(question):
    debut = time.perf_counter()
    appel = ask_json(PROMPT_SEUL.format(definitions=DEFINITIONS, question=question))
    data = appel["data"] if isinstance(appel["data"], dict) else {}
    return {"statut": "réponse directe", "resultat": {"valeur": data.get("valeur")},
            "tentatives": 1, "duree_s": time.perf_counter() - debut,
            "tokens_entree": appel["tokens_entree"], "tokens_sortie": appel["tokens_sortie"],
            "trace": [{"tentative": 1, "reponse": appel["texte"]}]}
