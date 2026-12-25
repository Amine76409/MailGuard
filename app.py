# Le petit site : une page, et quelques routes pour l'analyse.
import json
import os
import random
import threading
import webbrowser

from flask import Flask, jsonify, render_template, request

os.chdir(os.path.dirname(os.path.abspath(__file__)))
from analyse import analyser, analyser_fichier

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 8 * 1024 * 1024  # 8 Mo maximum
EXEMPLES = {"faux-paypal", "vrai-mail"}


def lire_json(fichier):
    with open(fichier, encoding="utf-8") as f:
        return json.load(f)


@app.get("/")
def accueil():
    return render_template("index.html", notes=lire_json("notes.json"), complet=lire_json("mesures.json"))


@app.post("/analyser")
def route_analyser():
    donnees = request.get_json(silent=True)
    texte = donnees.get("texte") if isinstance(donnees, dict) else None
    if not isinstance(texte, str) or not texte.strip():
        return jsonify(erreur="Colle un message ou un lien d'abord."), 400
    return jsonify(analyser(texte))


@app.post("/fichier")
def route_fichier():
    f = request.files.get("mail")
    if f is None or not (f.filename or "").lower().endswith(".eml"):
        return jsonify(erreur="Il faut un fichier .eml (un mail téléchargé)."), 400
    return jsonify(analyser_fichier(f.read()))


@app.get("/exemple/<nom>")
def route_exemple(nom):
    if nom not in EXEMPLES:
        return jsonify(erreur="Exemple inconnu."), 404
    with open(f"donnees/exemples/{nom}.eml", "rb") as f:
        return jsonify(analyser_fichier(f.read()))


@app.get("/entrainement")
def route_entrainement():
    # 8 messages au hasard, avec l'avis de la machine
    messages = random.sample(lire_json("donnees/entrainement.json"), 8)
    return jsonify([{**m, "analyse": analyser(m["texte"])} for m in messages])


@app.errorhandler(413)
def trop_gros(_):
    return jsonify(erreur="Fichier trop gros (8 Mo maximum)."), 413


if __name__ == "__main__":
    # le navigateur s'ouvre tout seul quand le modele est pret
    threading.Timer(1, webbrowser.open, ["http://localhost:5001"]).start()
    print("Ouvre http://localhost:5001 dans ton navigateur")
    app.run(host="127.0.0.1", port=5001)
