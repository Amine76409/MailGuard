# Entrainement des trois modeles : mails anglais, messages francais, liens.
import json
import math
import re

import joblib
import numpy as np
import pandas as pd
import sklearn
from sklearn.ensemble import RandomForestClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, precision_score, recall_score
from sklearn.model_selection import GroupKFold, train_test_split
from sklearn.pipeline import make_pipeline

from regles import FINS_LOUCHES, MOTIF_LIEN, MOTS_LIEN, domaine_principal, est_heberge, lire_lien

FORMAT = 2  # a changer quand le contenu de modele.joblib change


def nettoyer(texte):
    # on cache les liens, adresses et chiffres : le modele doit lire les MOTS
    texte = re.sub(r"<[^>]+>|\{[^}]*\}", " ", str(texte).lower())
    texte = re.sub(r"\S+@\S+", " adressemail ", texte)
    texte = MOTIF_LIEN.sub(" lienweb ", texte)
    return re.sub(r"\d+", " ", texte)


def nettoyer_francais(texte):
    # on cache aussi les indices propres au corpus (De:, Objet:, Lien vers:)
    texte = re.sub(r"(?im)^\s*(?:de|from|objet|sujet|à|contact|répondre à|lien vers|lien|bouton)\s*:", " ", str(texte))
    return nettoyer(re.sub(r"\[[^\]]*\]|[\"«»]", " ", texte)).replace("lienweb", " ").replace("adressemail", " ")


def nettoyer_lien(lien):
    # on enleve http(s) et www : dans les donnees ils donnaient la reponse !
    _, u, hote = lire_lien(lien)
    if u is None:
        return ""
    hote = hote.removeprefix("www.")
    return "^" + hote + "$" + u.path + ("?" + u.query if u.query else "")


def chiffres_du_lien(lien):
    # transforme un lien en liste de nombres
    _, u, hote = lire_lien(lien)
    if u is None:
        return [0] * 15
    hote = hote.removeprefix("www.")
    chemin = u.path + ("?" + u.query if u.query else "")
    tout = hote + chemin
    total = max(1, len(hote))
    hasard = -sum(hote.count(c) / total * math.log2(hote.count(c) / total) for c in set(hote))
    dom = domaine_principal(hote)
    return [
        len(hote), len(chemin), hote.count("."), hote.count("-"),
        sum(c.isdigit() for c in hote), sum(c.isdigit() for c in chemin),
        chemin.count("/"), len(u.query), tout.count("="), tout.count("@"),
        hasard, sum(m in tout.lower() for m in MOTS_LIEN),
        int(dom.split(".")[-1] in FINS_LOUCHES), int(est_heberge(hote)),
        int(re.fullmatch(r"[\d.]+", hote) is not None),
    ]


def risque_lien(modele, liens):
    # moyenne de deux avis : la forme du lien (chiffres) et ses lettres
    lettres = modele["lettres"].predict_proba([nettoyer_lien(l) for l in liens])[:, 1]
    forme = modele["forme"].predict_proba([chiffres_du_lien(l) for l in liens])[:, 1]
    return 0.6 * lettres + 0.4 * forme


def modele_mots(minimum=5):
    return make_pipeline(
        TfidfVectorizer(ngram_range=(1, 2), min_df=minimum, max_features=40000, sublinear_tf=True),
        LogisticRegression(C=5, max_iter=1000, class_weight="balanced"),
    )


def noter(vrai, prevu):
    return {
        "justesse": round(accuracy_score(vrai, prevu) * 100, 1),
        "precision": round(precision_score(vrai, prevu) * 100, 1),
        "rappel": round(recall_score(vrai, prevu) * 100, 1),
        "nombre": len(vrai),
    }


def lire_lignes(fichier):
    with open(fichier, encoding="utf-8") as f:
        return [l.strip() for l in f if l.strip() and not l.startswith("#")]


def groupes_ressemblants(textes, seuil=0.55):
    """Met dans le meme groupe les messages presque pareils (la meme arnaque recopiee)."""
    v = TfidfVectorizer(sublinear_tf=True).fit_transform(textes)
    proches = (v @ v.T).tocsr()
    groupe = list(range(len(textes)))

    def chef(i):
        while groupe[i] != i:
            i = groupe[i]
        return i

    for i in range(len(textes)):
        ligne = proches[i]
        for j, valeur in zip(ligne.indices, ligne.data):
            if j < i and valeur > seuil:
                groupe[chef(i)] = chef(j)
    return [chef(i) for i in range(len(textes))]


def charger_francais():
    d = pd.read_csv("donnees/francais.csv.gz")
    bons = pd.DataFrame({"texte": lire_lignes("donnees/bons_mails_fr.txt"), "label": 0})
    return pd.concat([d, bons], ignore_index=True)


def tester_francais(d):
    # 5 tours : a chaque fois on cache 1 message sur 5, sans jamais separer deux copies
    x = d["texte"].map(nettoyer_francais)
    risque = np.zeros(len(d))
    for appris, cache in GroupKFold(5).split(x, groups=groupes_ressemblants(x)):
        m = modele_mots(2).fit(x.iloc[appris], d["label"].iloc[appris])
        risque[cache] = m.predict_proba(x.iloc[cache])[:, 1]
    return risque


def entrainer():
    print("L'IA apprend (une a deux minutes, une seule fois)...")
    notes = {}

    print("  1/3 mails en anglais")
    mails = pd.read_csv("donnees/emails.csv.gz")
    x, y = mails["texte"].map(nettoyer), mails["label"]
    x1, x2, y1, y2 = train_test_split(x, y, test_size=0.2, random_state=1, stratify=y)
    anglais = modele_mots().fit(x1, y1)
    notes["anglais_facile"] = noter(y2, anglais.predict(x2))
    # test plus honnete : une source et des annees jamais vues
    cache = (mails["source"] == "SpamAssasin") | ((mails["source"] == "Nazario") & (mails["annee"] >= 2019))
    notes["anglais"] = noter(y[cache], modele_mots().fit(x[~cache], y[~cache]).predict(x[cache]))

    print("  2/3 messages en francais")
    fr = charger_francais()
    notes["francais"] = noter(fr["label"], tester_francais(fr) > 0.5)
    francais = modele_mots(2).fit(fr["texte"].map(nettoyer_francais), fr["label"])

    print("  3/3 liens")
    liens = pd.read_csv("donnees/liens.csv.gz")
    a, b, c, d = train_test_split(liens["url"], liens["label"], test_size=0.2, random_state=1, stratify=liens["label"])
    lien = {
        "lettres": make_pipeline(
            TfidfVectorizer(analyzer="char", ngram_range=(2, 4), min_df=4, max_features=50000, sublinear_tf=True),
            LogisticRegression(C=8, max_iter=1000)).fit(a.map(nettoyer_lien), c),
        "forme": RandomForestClassifier(150, min_samples_leaf=3, random_state=1, n_jobs=-1).fit([chiffres_du_lien(l) for l in a], c),
    }
    lien["forme"].n_jobs = 1
    notes["liens"] = noter(d, risque_lien(lien, b) > 0.5)

    with open("notes.json", "w", encoding="utf-8") as f:
        json.dump(notes, f, indent=2)
    joblib.dump({"format": FORMAT, "version": sklearn.__version__, "anglais": anglais, "francais": francais, "lien": lien},
                "modele.joblib", compress=3)
    for nom, n in notes.items():
        print("   ", nom, n)


if __name__ == "__main__":
    entrainer()
