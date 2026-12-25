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


def analyser_message(c):
    texte = c["texte"][:20000]
    enveloppe = c if "adresse" in c else None

    # 1. le texte
    lu = (c.get("objet", "") + "\n" + texte) if c.get("brut") else texte
    raisons, surligne = regles_texte(texte)[1:]
    if c.get("brut"):  # l'objet compte aussi, mais il n'est pas dans la lettre affichee
        deja = {r["type"] for r in raisons}
        raisons += [r for r in regles_texte(c["objet"])[1] if r["type"] not in deja]
    part_texte = nombre_points(raisons) / 100 * 0.8

    # 2. les liens (caches dans du HTML, ou ecrits dans le texte)
    trouves = [l for l in c.get("liens", []) if re.match(r"https?:", l["lien"].strip(), re.I)]
    pris = [(l["debut"], l["fin"]) for l in trouves]
    for t in MOTIF_LIEN.finditer(texte):
        if not any(d <= t.start() < f for d, f in pris):
            trouves.append({"debut": t.start(), "fin": t.end(), "lien": t.group().rstrip(".,;:!?")})
    liens = {}
    for l in trouves:
        adresse = l["lien"].strip()
        if adresse not in liens and len(liens) < 15:
            liens[adresse] = analyser_lien(adresse, courrier.lien_deguise(texte[l["debut"]:l["fin"]], adresse))
        surligne.append({"debut": l["debut"], "fin": l["fin"], "type": "lien", "titre": "Va vers " + (lire_lien(adresse)[2] or adresse)})
    pire = max((r["score"] for r in liens.values()), default=0)
    if pire >= 35:
        n = sum(r["score"] >= 35 for r in liens.values())
        raisons.append({"points": pire, "titre": "Lien louche" if n == 1 else f"{n} liens louches", "type": "lien",
                        "detail": "Regarde la radiographie du lien plus bas."})

    # 3. l'expediteur et les pieces jointes
    points_env = 0
    if enveloppe:
        env = courrier.regles_enveloppe(c)
        points_env = nombre_points(env)
        raisons += env

    # 4. l'IA
    francais = est_francais(lu)
    p, mots = lire_ia(lu, francais)
    # le modele francais a vu moins d'exemples, donc il pese un peu moins
    part_ia = 0 if p is None else max(0, p - 0.4) / 0.6 * (0.5 if francais else 0.6)

    score = melanger(part_ia, part_texte, pire / 100 * 0.85, points_env / 100 * 0.9)
    # expediteur officiel ET prouve par DMARC, sans lien louche : on baisse
    prouve = bool(enveloppe) and c["tampons"].get("dmarc") == "pass" and est_officiel(c["adresse"].split("@")[-1])
    if prouve and pire < 35 and points_env == 0:
        score = min(score, 20)

    parties = [
        {"nom": "Texte", "valeur": round(part_texte * 100)},
        {"nom": "IA", "valeur": round(part_ia * 100) if p is not None else None},
        {"nom": "Liens", "valeur": round(pire * 0.85) if liens else None},
        {"nom": "Expéditeur", "valeur": round(points_env * 0.9) if enveloppe else None},
    ]
    raisons.sort(key=lambda r: -r["points"])
    visible = None
    if enveloppe:
        visible = {k: c[k] for k in ("nom", "adresse", "reponse", "objet", "a", "date", "tampons", "pieces", "brut")} | {"prouve": prouve}
    return resultat("mail", score, ia=None if p is None else round(p * 100), mots=mots, langue="fr" if francais else "en", parties=parties,
                    raisons=raisons, liens=sorted(liens.values(), key=lambda r: -r["score"]), surligne=surligne, texte=texte, enveloppe=visible)
