"""Compare les trois systèmes sur les mêmes questions.

Lancement : python -m src.evaluate --split test
Résultats : reports/resultats_<split>.csv, résumé affiché, traces dans reports/traces/.
"""

import argparse
import json
from datetime import datetime

import pandas as pd

from src.agent import repondre
from src.baselines import llm_seul
from src.checks import Verificateur
from src.data import RACINE, charger, schema
from src.questions import QUESTIONS, est_correct

SYSTEMES = ["llm_seul", "un_coup", "boucle"]


def lancer(systeme, question, sch, verif):
    if systeme == "llm_seul":
        return llm_seul(question)
    if systeme == "un_coup":
        return repondre(question, sch, verif, max_tentatives=1)
    return repondre(question, sch, verif, max_tentatives=3)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--split", default="test2", choices=["dev", "test1", "test2"])
    parser.add_argument("--systemes", default=",".join(SYSTEMES))
    args = parser.parse_args()
    systemes = args.systemes.split(",")

    df = charger()
    sch = schema(df)
    verif = Verificateur(df)
    date = datetime.now().strftime("%Y%m%d_%H%M%S")
    dossier = RACINE / "reports" / "traces" / f"{date}_{args.split}"
    dossier.mkdir(parents=True, exist_ok=True)

    lignes = []
    for qid, split, question, reference in QUESTIONS:
        if split != args.split:
            continue
        ref = reference(df)
        for systeme in systemes:
            try:
                sortie = lancer(systeme, question, sch, verif)
                erreur = None
            except Exception as e:  # appel refusé, quota épuisé... on le note et on continue
                sortie, erreur = None, f"{type(e).__name__}: {e}"
            valeur = (sortie or {}).get("resultat") or {}
            valeur = valeur.get("valeur") if isinstance(valeur, dict) else None
            ligne = {
                "question": qid, "systeme": systeme, "reference": ref, "valeur": valeur,
                "correct": est_correct(valeur, ref),
                "statut": sortie["statut"] if sortie else "erreur",
                "tentatives": sortie["tentatives"] if sortie else None,
                "duree_s": round(sortie["duree_s"], 1) if sortie else None,
                "tokens_entree": sortie["tokens_entree"] if sortie else None,
                "tokens_sortie": sortie["tokens_sortie"] if sortie else None,
                "erreur": erreur,
            }
            lignes.append(ligne)
            print(f"{qid} {systeme:9s} ref={ref:.6g} valeur={valeur} correct={ligne['correct']} "
                  f"statut={ligne['statut']} tentatives={ligne['tentatives']} duree={ligne['duree_s']}s")
            with open(dossier / f"{qid}_{systeme}.json", "w", encoding="utf-8") as f:
                json.dump({"question": question, "reference": ref, **ligne,
                           "trace": sortie["trace"] if sortie else None},
                          f, ensure_ascii=False, indent=2, default=str)

    res = pd.DataFrame(lignes)
    res["verifie"] = res["statut"].eq("vérifié")
    res["verifie_mais_faux"] = res["verifie"] & ~res["correct"]
    res.to_csv(RACINE / "reports" / f"resultats_{args.split}.csv", index=False)

    resume = res.groupby("systeme", sort=False).agg(
        exactes=("correct", "sum"), questions=("correct", "size"),
        verifiees=("verifie", "sum"), verifiees_mais_fausses=("verifie_mais_faux", "sum"),
        duree_moy_s=("duree_s", "mean"), tentatives_moy=("tentatives", "mean"),
        tokens_entree=("tokens_entree", lambda s: s.sum() if s.notna().all() else None),
        tokens_sortie=("tokens_sortie", lambda s: s.sum() if s.notna().all() else None))
    print("\n" + resume.round(1).to_string())
    resume.round(1).to_csv(RACINE / "reports" / f"resume_{args.split}.csv")


if __name__ == "__main__":
    main()
