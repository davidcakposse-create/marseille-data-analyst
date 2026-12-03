"""Appel au modèle Gemini avec réponse JSON, temps et tokens."""

import json
import os
import time

from dotenv import load_dotenv
from google import genai
from google.genai import errors

from src.data import RACINE

load_dotenv(RACINE / ".env")
_client = None


def modele():
    nom = os.getenv("GEMINI_MODEL")
    if not os.getenv("GEMINI_API_KEY") or not nom:
        raise RuntimeError("Renseigner GEMINI_API_KEY et GEMINI_MODEL dans le fichier .env")
    return nom


def ask_json(prompt, essais=5):
    """Envoie le prompt et renvoie la réponse JSON avec le temps et les tokens.

    Un usage inconnu est laissé à None (jamais 0).
    """
    global _client
    nom = modele()
    if _client is None:
        _client = genai.Client(http_options={"timeout": 60000})

    debut = time.perf_counter()
    for i in range(essais):
        try:
            reponse = _client.models.generate_content(
                model=nom, contents=prompt,
                config={"response_mime_type": "application/json", "temperature": 0})
            break
        except errors.APIError as e:
            # quota gratuit dépassé (429) ou serveur surchargé (503) : on attend et on réessaie
            if e.code in (429, 500, 503) and i < essais - 1:
                time.sleep(10 * 2 ** i)  # 10, 20, 40, 80 s
                continue
            raise
    duree = time.perf_counter() - debut

    usage = reponse.usage_metadata
    entree = getattr(usage, "prompt_token_count", None)
    sortie = getattr(usage, "candidates_token_count", None)
    if sortie is not None:
        sortie += getattr(usage, "thoughts_token_count", None) or 0

    try:
        data = json.loads(reponse.text or "")
    except json.JSONDecodeError:
        data = None
    return {"data": data, "texte": reponse.text, "duree_s": duree,
            "tokens_entree": entree, "tokens_sortie": sortie}
