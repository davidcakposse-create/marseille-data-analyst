# Données

Source : DVF géolocalisées (Etalab), https://files.data.gouv.fr/geo-dvf/latest/csv/
Département 13, années 2021 à 2025. Fichiers téléchargés le 3 décembre 2026.

Les fichiers bruts vont dans `data/raw/` (non suivi par Git). Depuis le dossier du projet
(sous Windows, dans Git Bash) :

```sh
mkdir data/raw
for y in 2021 2022 2023 2024 2025; do
  curl -L -o data/raw/dvf_13_$y.csv.gz https://files.data.gouv.fr/geo-dvf/latest/csv/$y/departements/13.csv.gz
done
```

On garde seulement Marseille : codes commune 13201 à 13216 (un par arrondissement).

À savoir : une vente (`id_mutation`) peut prendre plusieurs lignes (appartement + cave + parking...).
La `valeur_fonciere` est alors répétée sur chaque ligne. Il faut regrouper par vente avant de calculer un prix au m².
