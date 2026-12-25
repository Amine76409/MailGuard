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


def lire_francais():
    # les noms de fichiers et de colonnes sont en chinois (l'autrice est chinoise)
    p = pd.read_csv(telecharger(FRANCAIS, "法语钓鱼语料_319条.csv"))
    p = p[p["类型"].isin(["邮件", "短信", "网页"])]  # mails, SMS et pages web
    p = p[~p["原文（法语）"].str.startswith("[")]    # enleve les descriptions
    sms = pd.read_csv(telecharger(FRANCAIS, "法语垃圾短信_1272条.csv"))
    normaux = sms[sms["标签(1=垃圾,0=正常)"] == 0]
    return pd.concat([
        pd.DataFrame({"texte": p["原文（法语）"], "label": 1}),
        pd.DataFrame({"texte": normaux["短信内容（法语）"], "label": 0}),
    ]).drop_duplicates("texte")


def main():
    os.makedirs(BRUTS, exist_ok=True)

    mails = pd.concat([
        lire_mails("Nazario.csv", 1, 1),         # vrai phishing 2015-2022
        lire_mails("Nigerian_Fraud.csv", 1, 1),  # arnaques a l'heritage
        lire_mails("SpamAssasin.csv", 0, 0),     # mails normaux
        lire_mails("CEAS_08.csv", 0, 0).sample(8000, random_state=1),
    ])
    mails = mails[mails["texte"].str.len() > 40]
    # tres important : enlever les doublons, sinon le test est truque
    mails["debut"] = mails["texte"].str.lower().str.replace(r"\W+", " ", regex=True).str[:300]
    mails = mails.drop_duplicates("debut").drop(columns="debut")
    mails.to_csv("donnees/emails.csv.gz", index=False)

    liens = pd.read_excel(telecharger(LIENS, "data_bal - 20000.xlsx"))
    liens = liens.rename(columns={"URLs": "url", "Labels": "label"})
    liens = liens.drop_duplicates("url")
    liens.to_csv("donnees/liens.csv.gz", index=False)

    francais = lire_francais()
    francais.to_csv("donnees/francais.csv.gz", index=False)
    print("Messages francais :", francais["label"].value_counts().to_dict())

    print(mails.groupby(["source", "label"]).size())
    print("Liens :", len(liens))


if __name__ == "__main__":
    main()
