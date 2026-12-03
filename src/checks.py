"""Vérifications faites en Python sur le résultat, sans le modèle.

Le résultat attendu de analyse(df) :
{"valeur": nombre, "unite": ..., "statistique": ..., "ids_ventes": [...],
 "filtres": {"annee": ..., "arrondissement": ..., "type_bien": ..., "pieces": ...,
             "autre_condition": ...}}

Ce qui est vérifié :
1. le format du résultat ;
2. chaque vente n'est comptée qu'une fois ;
3. les ventes listées respectent les filtres annoncés et la définition du type de bien ;
4. aucune vente qui respecte ces filtres n'a été oubliée ;
5. la valeur se retrouve en recalculant la statistique sur les ventes listées ;
6. la valeur est plausible pour son unité.
"""

import math

from src.data import ventes_simples

UNITES = {
    "eur_m2": (500, 20000),
    "eur": (10_000, 50_000_000),
    "m2": (5, 1000),
    "nombre": (0, None),
    "pourcent": (-100, 1000),
    "arrondissement": (1, 16),
}
STATISTIQUES = ["mediane", "moyenne", "nombre", "autre"]
# colonne à recalculer selon l'unité
COLONNE = {"eur_m2": "prix_m2", "eur": "valeur_fonciere", "m2": "surface_reelle_bati"}
FILTRES = {"annee": "annee", "arrondissement": "arrondissement", "pieces": "nombre_pieces_principales"}


def _liste(x):
    if x is None:
        return None
    return set(x) if isinstance(x, list) else {x}


def _nombre(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)


class Verificateur:
    def __init__(self, df):
        self.df = df
        self.ventes = df.groupby("id_mutation")[["annee", "arrondissement"]].first()
        # pour une vente d'un appartement ou d'une maison : les infos du bien lui-même
        self.simples = {t: ventes_simples(df, t) for t in ("Appartement", "Maison")}

    def _exemples(self, ids, n=2):
        """Montre toutes les lignes de quelques ventes, pour que le modèle comprenne l'erreur."""
        colonnes = ["id_mutation", "nature_mutation", "valeur_fonciere", "type_local",
                    "surface_reelle_bati", "nombre_pieces_principales", "annee", "arrondissement"]
        lignes = self.df[self.df["id_mutation"].isin(list(ids)[:n])][colonnes]
        return lignes.to_string(index=False)

    def verifier(self, r):
        """Renvoie la liste des problèmes trouvés (liste vide = tout est bon)."""
        if not isinstance(r, dict):
            return ["analyse(df) doit renvoyer un dict."]
        problemes = []

        # 1. format
        valeur, unite, stat = r.get("valeur"), r.get("unite"), r.get("statistique")
        if not _nombre(valeur):
            problemes.append(f"'valeur' doit être un nombre fini, reçu : {valeur!r}.")
        if unite not in UNITES:
            problemes.append(f"'unite' doit être l'une de {list(UNITES)}, reçu : {unite!r}.")
        if stat not in STATISTIQUES:
            problemes.append(f"'statistique' doit être l'une de {STATISTIQUES}, reçu : {stat!r}.")
        ids = r.get("ids_ventes")
        if not isinstance(ids, list) or not ids:
            problemes.append("'ids_ventes' doit être une liste non vide des id_mutation utilisés.")
        if problemes:
            return problemes

        # 2. doublons
        uniques = set(ids)
        if len(ids) > len(uniques):
            problemes.append(
                f"{len(ids) - len(uniques)} ventes sont comptées plusieurs fois (même id_mutation). "
                "Une vente peut occuper plusieurs lignes : il faut la compter une seule fois.")
        inconnus = uniques - set(self.ventes.index)
        if inconnus:
            problemes.append(f"{len(inconnus)} id_mutation n'existent pas dans les données.")
            return problemes

        # 3. filtres et définition du type de bien
        filtres = r.get("filtres") or {}
        type_bien = filtres.get("type_bien")
        table = self.simples.get(type_bien)
        if table is not None:
            hors = sorted(uniques - set(table.index))
            if hors:
                problemes.append(
                    f"{len(hors)} ventes ne sont pas des ventes d'un(e) {type_bien} au sens des définitions "
                    "(exactement un bien de ce type dans toute la vente, aucun autre appartement, maison "
                    "ou local, prix renseigné et surface > 0). Exemple(s) :\n" + self._exemples(hors))
            infos = table.loc[sorted(uniques & set(table.index))]
        else:
            infos = self.ventes.loc[sorted(uniques)]

        for cle, col in FILTRES.items():
            attendu = _liste(filtres.get(cle))
            if attendu and col in infos:
                hors = infos.index[~infos[col].isin(attendu)]
                if len(hors):
                    problemes.append(f"{len(hors)} ventes ne respectent pas {cle} = {sorted(attendu)}. "
                                     "Exemple(s) :\n" + self._exemples(hors))
        if problemes:
            return problemes

        # 4. ventes oubliées (seulement si les filtres décrivent toute la sélection)
        if table is not None and not filtres.get("autre_condition"):
            attendues = table
            for cle, col in FILTRES.items():
                attendu = _liste(filtres.get(cle))
                if attendu:
                    attendues = attendues[attendues[col].isin(attendu)]
            oubliees = sorted(set(attendues.index) - uniques)
            if oubliees:
                problemes.append(
                    f"{len(oubliees)} ventes respectent les filtres annoncés mais ne sont pas dans "
                    "ids_ventes (ventes oubliées). Exemple(s) :\n" + self._exemples(oubliees))

        # 5. recalcul de la statistique sur les ventes listées
        if not problemes and table is not None and unite in COLONNE and stat in ("mediane", "moyenne"):
            serie = infos[COLONNE[unite]]
            attendu = serie.median() if stat == "mediane" else serie.mean()
            if abs(valeur - attendu) > max(0.01, 0.001 * abs(attendu)):
                problemes.append(
                    f"En recalculant la {stat} de {COLONNE[unite]} sur les ventes listées, on trouve "
                    f"{attendu:.2f} et non {valeur}. La valeur ne correspond pas aux ventes listées "
                    "(une ligne par vente : la ligne du bien).")

        # 6. plausibilité
        if not problemes:
            bas, haut = UNITES[unite]
            if valeur < bas or (haut is not None and valeur > haut):
                problemes.append(f"Valeur {valeur} peu plausible pour l'unité {unite} "
                                 f"(attendu entre {bas} et {haut}).")
            if unite == "pourcent" and valeur == 0:
                problemes.append("Résultat exactement 0 % : suspect. Vérifier que le calcul ne cherche "
                                 "pas une information dans des lignes qui ont été filtrées avant.")
            if unite == "nombre" and valeur != len(uniques):
                problemes.append(f"La valeur ({valeur}) ne correspond pas au nombre de ventes listées "
                                 f"({len(uniques)}).")
        return problemes
