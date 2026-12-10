"""Démo : poser une question sur l'immobilier à Marseille.

Lancement : streamlit run app.py
"""

import json
from datetime import datetime

import matplotlib.pyplot as plt
import streamlit as st

from src.agent import repondre
from src.checks import Verificateur
from src.data import RACINE, charger, schema, ventes_simples

UNITES = {"eur_m2": "€/m²", "eur": "€", "m2": "m²", "nombre": "", "pourcent": "%", "arrondissement": ""}
EXEMPLES = [
    "Quel est le prix médian au m² des appartements vendus dans le 8e arrondissement en 2024 ?",
    "Combien de maisons ont été vendues dans le 9e arrondissement en 2025 ?",
    "Quel arrondissement a le prix médian au m² des appartements le plus bas en 2024 ?",
]


@st.cache_resource
def preparer():
    df = charger()
    return df, schema(df), Verificateur(df)


st.set_page_config(page_title="Marseille Data Analyst", layout="wide")
st.title("Marseille Data Analyst")
st.caption("Questions chiffrées sur les ventes immobilières à Marseille (DVF 2021-2025). "
           "Le modèle écrit le code, on l'exécute et on vérifie le résultat avant de répondre.")

df, sch, verif = preparer()
exemple = st.selectbox("Exemples", [""] + EXEMPLES)
question = st.text_input("Votre question", value=exemple)
max_tentatives = st.sidebar.slider("Tentatives maximum", 1, 5, 3)

if st.button("Analyser", type="primary") and question:
    with st.spinner("Analyse en cours..."):
        sortie = repondre(question, sch, verif, max_tentatives=max_tentatives)

    # on garde chaque exécution, utile si le réseau manque pendant la démo
    dossier = RACINE / "reports" / "traces" / "app"
    dossier.mkdir(parents=True, exist_ok=True)
    nom = datetime.now().strftime("%Y%m%d_%H%M%S") + ".json"
    with open(dossier / nom, "w", encoding="utf-8") as f:
        json.dump({"question": question, **{k: v for k, v in sortie.items() if k != "resultat"}},
                  f, ensure_ascii=False, indent=2, default=str)

    r = sortie["resultat"] if isinstance(sortie["resultat"], dict) else {}
    if sortie["statut"] == "vérifié":
        valeur = r.get("valeur")
        texte = f"{valeur:,.0f}".replace(",", " ") if isinstance(valeur, (int, float)) and abs(valeur) >= 100 else valeur
        unite = UNITES.get(r.get("unite"), "")
        if r.get("unite") == "arrondissement" and isinstance(valeur, (int, float)):
            texte = f"{int(valeur)}{'er' if int(valeur) == 1 else 'e'} arrondissement"
        elif unite:
            texte = f"{texte} {unite}"
        st.success(f"**{texte}** : vérifié en {sortie['tentatives']} tentative(s)")
    else:
        st.error(f"Pas de réponse vérifiée après {sortie['tentatives']} tentatives. "
                 "Le dernier résultat n'est pas fiable.")

    c1, c2, c3 = st.columns(3)
    c1.metric("Temps total", f"{sortie['duree_s']:.1f} s")
    c2.metric("Tokens (entrée / sortie)", f"{sortie['tokens_entree']} / {sortie['tokens_sortie']}")
    c3.metric("Ventes utilisées", len(set(r.get("ids_ventes") or [])))

    # graphique calculé ici, à partir des ventes retenues, pas par le modèle
    filtres = r.get("filtres") or {}
    if sortie["statut"] == "vérifié" and filtres.get("type_bien") in ("Appartement", "Maison"):
        biens = ventes_simples(df, filtres["type_bien"])
        biens = biens[biens.index.isin(set(r["ids_ventes"]))]
        fig, ax = plt.subplots(figsize=(7, 3))
        ax.hist(biens["prix_m2"].clip(upper=15000), bins=40, color="#3b6ea5")
        ax.set_xlabel("Prix au m² (€)")
        ax.set_ylabel("Ventes")
        ax.set_title(f"Ventes retenues : {len(biens)}")
        st.pyplot(fig)

    st.subheader("Trace de la boucle")
    for t in sortie["trace"]:
        ok = not t["problemes"]
        with st.expander(f"Tentative {t['tentative']} : {'vérification OK' if ok else 'échec'}", expanded=not ok):
            st.write(t.get("explication") or "")
            st.code(t["code"], language="python")
            st.write("Résultat :", t["resultat"])
            for p in t["problemes"]:
                st.warning(p)
