"""Exécute le code écrit par le modèle dans un processus Python séparé.

Attention : ce n'est pas un bac à sable. Le code a les mêmes droits que l'utilisateur.
On limite seulement le temps d'exécution. (Même principe que LocalPythonRunner du TP 3.)
"""

import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from src.data import FICHIER

MARQUEUR = "@@RESULTAT@@"

LANCEUR = f'''
import json, sys
import pandas as pd

df = pd.read_parquet(sys.argv[1])
espace = {{}}
exec(open(sys.argv[2], encoding="utf-8").read(), espace)
resultat = espace["analyse"](df)

def convertir(o):
    if hasattr(o, "tolist"):
        return o.tolist()
    if hasattr(o, "item"):
        return o.item()
    return str(o)

print("{MARQUEUR}" + json.dumps(resultat, default=convertir))
'''


def executer(code, timeout=30):
    """Renvoie {"ok": True, "resultat": ...} ou {"ok": False, "erreur": ...}."""
    debut = time.perf_counter()
    with tempfile.TemporaryDirectory() as dossier:
        lanceur = Path(dossier) / "lanceur.py"
        fichier_code = Path(dossier) / "code.py"
        lanceur.write_text(LANCEUR, encoding="utf-8")
        fichier_code.write_text(code, encoding="utf-8")
        env = {**os.environ, "PYTHONIOENCODING": "utf-8"}
        try:
            p = subprocess.run([sys.executable, str(lanceur), str(FICHIER), str(fichier_code)],
                               capture_output=True, text=True, encoding="utf-8",
                               timeout=timeout, env=env)
        except subprocess.TimeoutExpired:
            return {"ok": False, "erreur": f"Temps d'exécution dépassé ({timeout} s). "
                    "Le code est trop lent : remplacer apply et lambda par des opérations vectorisées, "
                    "par exemple créer une colonne booléenne puis groupby('id_mutation')[colonne].sum().",
                    "duree_s": time.perf_counter() - debut}
    duree = time.perf_counter() - debut

    if p.returncode != 0:
        # on garde la fin de l'erreur, c'est la partie utile
        return {"ok": False, "erreur": p.stderr[-1500:], "duree_s": duree}
    for ligne in p.stdout.splitlines():
        if ligne.startswith(MARQUEUR):
            return {"ok": True, "resultat": json.loads(ligne[len(MARQUEUR):]), "duree_s": duree}
    return {"ok": False, "erreur": "La fonction analyse(df) n'a rien renvoyé.", "duree_s": duree}
