# Marseille Data Analyst

Projet du hackathon du cours « Large Language Models in Data Science » (M2, Aix-Marseille Université), 4 décembre 2026.

## Équipe

- David Cakposse
- (à compléter)

## Le problème

On veut répondre à des questions chiffrées sur l'immobilier à Marseille, par exemple :

> Quel est le prix médian au m² des appartements dans le 8e arrondissement en 2024 ?

Un LLM seul répond souvent de mémoire et se trompe. Ici, le modèle écrit le code d'analyse, on l'exécute sur les vraies données, on vérifie le résultat, et il corrige son code si la vérification échoue.

## Les données

Demandes de valeurs foncières (DVF), data.gouv.fr, filtrées sur Marseille (codes commune 13201 à 13216).
Les fichiers bruts ne sont pas dans le dépôt. Pour les récupérer : voir `data/README.md` (à venir).

## Fonctionnement

1. Le modèle reçoit la question et le schéma des données, puis écrit du code pandas.
2. Le code est exécuté.
3. Des vérifications sont faites en Python : erreur d'exécution, résultat vide, valeur hors plage, doublons.
4. Si une vérification échoue, l'erreur est renvoyée au modèle, qui corrige son code (3 tentatives au maximum).
5. On renvoie la réponse, un graphique et la trace des étapes.

## Comparaison

Sur les mêmes questions de test, avec des réponses calculées à la main au préalable :

- le modèle seul, sans exécution ;
- le CSV donné directement dans le prompt ;
- notre boucle.

On compare l'exactitude, le temps total et le nombre de tokens. Résultats dans `reports/` (à venir).

## Installation

```sh
python -m venv .venv
.venv\Scripts\Activate.ps1        # Windows
pip install -r requirements.txt
```

Copier `.env.example` en `.env` et y mettre sa clé Gemini.

## Lancement

À venir.

## Organisation

```text
src/         code de la boucle et des vérifications
data/        données préparées et instructions de téléchargement
notebooks/   essais
reports/     résultats, traces et présentation
```
