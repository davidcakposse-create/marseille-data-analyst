# Marseille Data Analyst

Projet du hackathon du cours « Large Language Models in Data Science » (M2, Aix-Marseille Université), 4 décembre 2026.

## Équipe

- David Cakposse
- (à compléter)

## Le problème

On veut répondre à des questions chiffrées sur l'immobilier à Marseille, par exemple :

> Quel est le prix médian au m² des appartements dans le 8e arrondissement en 2024 ?

Un LLM seul répond souvent de mémoire et se trompe. Ici, le modèle écrit le code d'analyse, on l'exécute sur les vraies données, on vérifie le résultat, et il corrige son code si la vérification échoue.

Pour qui : une personne qui a besoin d'un chiffre fiable sur le marché marseillais sans écrire de code
(un acheteur ou un vendeur, un journaliste local, un chargé d'études d'une collectivité).
Elle obtient la valeur, les ventes utilisées et la trace du calcul, ou un message clair quand
le résultat n'a pas pu être vérifié.

## Les données

Demandes de valeurs foncières (DVF), data.gouv.fr, filtrées sur Marseille (codes commune 13201 à 13216).
Les fichiers bruts ne sont pas dans le dépôt. Pour les récupérer : voir `data/README.md`.

## Fonctionnement

1. Le modèle reçoit la question, le schéma des données et les définitions, puis écrit une fonction pandas
   `analyse(df)`. Elle renvoie la valeur, mais aussi la liste des ventes utilisées et les filtres appliqués.
2. Le code est exécuté dans un processus séparé (30 s maximum).
3. Des vérifications sont faites en Python, sans le modèle (`src/checks.py`) :
   - chaque vente n'est comptée qu'une fois (une vente peut occuper plusieurs lignes) ;
   - les ventes listées respectent les filtres annoncés et la définition du type de bien ;
   - aucune vente qui respecte ces filtres n'a été oubliée ;
   - en recalculant la médiane ou la moyenne sur les ventes listées, on retrouve la valeur ;
   - la valeur est plausible.
4. Si une vérification échoue, le problème (avec des exemples de lignes) est renvoyé au modèle,
   qui corrige son code. 3 tentatives au maximum.
5. On renvoie la réponse, un graphique des ventes retenues et la trace des tentatives.

## Comparaison

Trois systèmes, sur les mêmes questions, avec le même modèle (`gemini-3.5-flash-lite`) :

- **modèle seul** : il répond directement, sans les données ;
- **code en un coup** : il écrit le code une seule fois, sans correction (on note seulement
  si la vérification serait passée) ;
- **boucle** : notre système.

Le modèle est un modèle Gemini rapide, utilisable avec l'offre gratuite. Température 0.
Mettre tout le fichier dans le prompt n'est pas possible (près de 200 000 lignes) : la baseline
« code en un coup » permet de mesurer ce qu'apportent la vérification et la correction.

Les réponses de référence sont calculées avant de lancer les systèmes (`src/questions.py`).
On compare l'exactitude, le temps total (corrections comprises) et le nombre de tokens.
Le coût API est de 0 € (offre gratuite) ; les tokens donnent le coût en cas d'offre payante.
Il n'y a aucune attente d'une personne dans la boucle.

Les résultats et les traces des exécutions sont enregistrés dans `reports/`.

## Notions du cours utilisées

- appel à l'API Gemini avec sortie JSON structurée ;
- génération de code pandas exécuté par un outil (processus séparé, limite de temps) ;
- boucle d'agent : action, observation, vérification indépendante, correction, arrêt
  (réponse vérifiée ou 3 tentatives) ;
- évaluation : réponses de référence fixées avant, jeux de mise au point et de test séparés,
  comparaison avec des baselines (qualité, temps, tokens), usage inconnu noté « inconnu » et pas 0,
  échecs rapportés tels quels.

## Installation

```sh
python -m venv .venv
.venv\Scripts\Activate.ps1        # Windows
pip install -r requirements.txt
```

Copier `.env.example` en `.env` et y mettre sa clé Gemini.

## Lancement

```sh
python -m src.prepare_data              # une fois, après le téléchargement (data/README.md)
streamlit run app.py                    # la démo
python -m src.evaluate --split test2    # la comparaison avec les baselines
python -m pytest                        # tests des vérifications (sans appel au modèle)
```

## Organisation

```text
app.py                 page de démo (Streamlit)
src/prepare_data.py    filtre Marseille et enregistre les données en parquet
src/data.py            chargement, schéma envoyé au modèle, définitions communes
src/llm.py             appel à Gemini (réponse JSON, temps, tokens)
src/runner.py          exécution du code écrit par le modèle (processus séparé, 30 s max)
src/checks.py          vérifications en Python, sans le modèle
src/agent.py           la boucle : code -> exécution -> vérification -> correction
src/baselines.py       baseline « modèle seul »
src/questions.py       questions d'évaluation et réponses de référence
src/evaluate.py        comparaison des trois systèmes
tests/                 tests des vérifications
reports/               résultats et traces
```

Le code écrit par le modèle tourne dans un processus séparé avec une limite de temps,
mais ce n'est pas un bac à sable : il a les mêmes droits que l'utilisateur.
