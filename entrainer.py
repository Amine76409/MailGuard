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


