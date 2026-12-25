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


def analyser_lien(lien, deguise=None):
    points, raisons = regles_lien(lien)
    propre, _, hote = lire_lien(lien)
    if deguise:
        raisons.insert(0, {"points": 60, "titre": "Lien déguisé", "detail": f"Le texte affiche {deguise[0]}, mais tu irais sur {deguise[1]}."})
        points = nombre_points(raisons)
    if est_officiel(hote) and not raisons:
        ia, score = 0.0, 1
    else:
        ia = float(entrainer.risque_lien(MODELES["lien"], [lien])[0])
        if est_heberge(hote) and points < 20:
            ia /= 2  # beaucoup de vrais petits sites sont heberges gratuitement
        # l'IA seule ne suffit pas a condamner un lien : 32 % maximum
        score = melanger(ia ** 2 * 0.32, points / 100)
    return {"lien": propre, "hote": hote, "score": score, "ia": round(ia * 100), "raisons": raisons, "morceaux": decouper(lien)}


def lire_ia(texte, francais):
    """Renvoie le risque donne par l'IA (0 a 1) et les mots qui ont le plus compte."""
    modele = MODELES["francais" if francais else "anglais"]
    propre = (entrainer.nettoyer_francais if francais else entrainer.nettoyer)(texte)
    if len(re.findall(r"[a-zà-ÿ]{2,}", propre)) < 4:
        return None, []  # trop court pour avoir un avis
    tfidf, logit = modele.steps[0][1], modele.steps[1][1]
    v = tfidf.transform([propre])
    noms = tfidf.get_feature_names_out()
    poids = sorted(((v[0, i] * logit.coef_[0][i], noms[i]) for i in v.nonzero()[1]), reverse=True)
    mots = [n for p, n in poids if p > 0.15 and n not in ("lienweb", "adressemail")][:6]
    return float(modele.predict_proba([propre])[0][1]), mots


def resultat(genre, score, **reste):
    vide = {"parties": [], "raisons": [], "liens": [], "surligne": [], "mots": [], "ia": None, "langue": "", "enveloppe": None, "texte": ""}
    return {**vide, "genre": genre, "score": score, "verdict": verdict(score), **reste}


def analyser(texte):
    """Analyse ce que l'utilisateur a colle : un lien, un mail brut ou un message."""
    texte = texte.replace("\r", "").strip()[:200000]
    seul = MOTIF_LIEN.fullmatch(texte) or (len(texte.split()) == 1 and "." in texte and "@" not in texte.split("/")[0])
    if seul:
        r = analyser_lien(texte)
        return resultat("lien", r["score"], ia=r["ia"], raisons=r["raisons"], liens=[r], texte=texte)
    if courrier.ressemble_a_un_mail_brut(texte):
        return analyser_fichier(texte.encode("utf-8", "replace"))
    return analyser_message(courrier.lire_copie(texte) or {"texte": texte})


def analyser_fichier(octets):
    return analyser_message(courrier.lire_mail(octets))


