# On melange l'IA et les regles pour faire un score sur 100.
import os
import re

import joblib
import sklearn

import courrier
import entrainer
from regles import (MOTIF_LIEN, domaine_principal, est_francais, est_heberge, est_officiel, lire_lien, nombre_points,
                    regles_lien, regles_texte)


def charger():
    # si le modele n'existe pas (ou est trop vieux), on le refait
    if os.path.exists("modele.joblib"):
        try:
            m = joblib.load("modele.joblib")
            if m["version"] == sklearn.__version__ and m.get("format") == entrainer.FORMAT:
                return m
        except Exception:
            print("Ancien modele illisible, on recommence.")
    entrainer.entrainer()
    return joblib.load("modele.joblib")


MODELES = charger()


def melanger(*risques):
    # plusieurs petits risques ensemble font un gros risque
    reste = 1
    for r in risques:
        reste *= 1 - r
    return min(99, round((1 - reste) * 100))


def verdict(score):
    if score >= 65:
        return "Dangereux"
    if score >= 35:
        return "Suspect"
    return "Rien de louche"


def decouper(lien):
    # les morceaux du lien, pour la radiographie
    propre, u, hote = lire_lien(lien)
    if u is None or not hote:
        return {"domaine": lien}
    dom = domaine_principal(hote)
    return {"protocole": u.scheme + "://", "compte": u.netloc.rsplit("@", 1)[0] + "@" if "@" in u.netloc else "",
            "sous": hote[: len(hote) - len(dom)], "domaine": dom, "chemin": u.path + ("?" + u.query if u.query else "")}


