# Ce script telecharge les donnees publiques et les nettoie.
# A lancer une seule fois (deja fait si les fichiers .gz sont dans donnees/).
import os
import urllib.parse
import urllib.request

import pandas as pd

MAILS = "https://raw.githubusercontent.com/rokibulroni/Phishing-Email-Dataset/main/"
LIENS = "https://raw.githubusercontent.com/ESDAUNG/PhishDataset/main/"
FRANCAIS = "https://raw.githubusercontent.com/Chloeyixin/french-phishing-corpus/main/data/"
BRUTS = "donnees/bruts/"


def telecharger(base, nom):
    # on ne telecharge pas deux fois le meme fichier
    chemin = BRUTS + nom
    if not os.path.exists(chemin):
        print("Telechargement de", nom)
        urllib.request.urlretrieve(base + urllib.parse.quote(nom), chemin)
    return chemin


def lire_mails(nom, garder_label, label_final):
    d = pd.read_csv(telecharger(MAILS, nom))
    d = d[d["label"] == garder_label]
    texte = d["subject"].fillna("") + "\n" + d["body"].fillna("")
    annee = d["date"].astype(str).str.extract(r"(20\d\d)")[0]
    # on garde 5000 caracteres par mail, ca suffit
    return pd.DataFrame({
        "texte": texte.str.slice(0, 5000),
        "label": label_final,
        "source": nom.replace(".csv", ""),
        "annee": annee,
    })


