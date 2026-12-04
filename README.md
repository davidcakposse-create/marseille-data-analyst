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

### Résultats (test2 : 10 questions jamais vues pendant la mise au point)

| Système | Réponses exactes | Réponses vérifiées | Vérifiées mais fausses | Temps moyen | Tokens (entrée / sortie) |
|---|---|---|---|---|---|
| Modèle seul | 2 / 10 | - | - | 4,8 s | 2 579 / 667 |
| Code en un coup | 8 / 10 | 5 | 0 | 10,6 s | 13 209 / 5 749 |
| Boucle | 8 / 10 | 7 | 0 | 13,1 s | 30 236 / 10 468 |

Ce qu'on en retient :
- sans les données, le modèle invente ses chiffres (2 bonnes réponses sur 10) ;
- la boucle ne donne pas plus de bonnes réponses que le code en un coup, mais elle en fait
  **vérifier** davantage (7 contre 5), et aucune réponse vérifiée n'est fausse.
  Quand la boucle ne peut pas vérifier sa réponse, elle le dit ;
- elle coûte environ 2 fois plus de tokens et un peu plus de temps.

Les 3 échecs de la boucle : deux fois le modèle a gardé des ventes « maison + local commercial »
exclues par la définition (N4, N8), et une fois il n'a pas réussi à calculer la part de ventes
avec dépendance (N6). Les vérifications l'ont signalé à chaque fois.

Historique (`reports/`) : sur le premier jeu de test (test1), la boucle avait validé deux réponses
fausses (ventes oubliées, part à 0 %). Nous avons alors ajouté le contrôle des ventes oubliées et le
recalcul de la statistique. Comme ces changements ont été faits en regardant test1, nous avons
écrit un nouveau jeu de questions (test2) pour la mesure finale.

Les réponses de référence ont été recalculées une seconde fois avec un code écrit séparément :
les 25 valeurs sont identiques.

### Exemples de traces (`reports/traces/20261203_233051_test2/`)

- Cas normal, `N5_boucle.json` : « Dans quel arrondissement a-t-on vendu le plus d'appartements
  en 2023 ? ». Tentative 1 : le code plante (`'DataFrame' object is not callable`). L'erreur est
  renvoyée au modèle. Tentative 2 : 8e arrondissement, vérifié, exact. Le code en un coup donne
  aussi 8, mais sa réponse ne passe pas la vérification.
- Correction d'une erreur de données, `N1_boucle.json` : la tentative 1 garde une vente de deux
  appartements (un dans le 13e, un dans le 9e). La vérification le signale avec les lignes en
  exemple, la tentative 2 l'enlève et donne la bonne médiane.
- Cas difficile, `N4_boucle.json` : la tentative 1 dépasse 30 s, les tentatives 2 et 3 gardent
  2 ventes « maison + local commercial ». Le chiffre (95 m²) est juste, mais la boucle s'arrête
  après 3 tentatives sans le déclarer vérifié.

Les exécutions de la page de démo sont enregistrées dans `reports/traces/app/`.

## Notions du cours utilisées

- appel à l'API Gemini avec sortie JSON structurée ;
- génération de code pandas exécuté par un outil (processus séparé, limite de temps) ;
- boucle d'agent : action, observation, vérification indépendante, correction, arrêt
  (réponse vérifiée ou 3 tentatives) ;
- évaluation : réponses de référence fixées avant, jeux de mise au point et de test séparés,
  comparaison avec des baselines (qualité, temps, tokens), usage inconnu noté « inconnu » et pas 0,
  échecs rapportés tels quels.

## Limites

- Le modèle n'arrive pas toujours à appliquer la définition d'une vente (N4, N8) ni à calculer
  une part (N6).
- Environ 1 % des ventes d'appartements et 4 % des ventes de maisons ont plusieurs lignes
  identiques pour le même type de bien (peut-être un seul bien répété). Notre définition les
  exclut ; les références et les vérifications suivent la même règle.
- Les moyennes sont sensibles aux prix aberrants (une centaine de ventes d'appartements à moins
  de 100 €/m²). Les médianes le sont beaucoup moins.
- Le temps dépend des serveurs de Gemini : un appel a pris 42 s le 4 décembre au matin, contre
  2 à 6 s d'habitude.
- 10 questions de test : c'est peu pour mesurer finement les différences entre systèmes.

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
