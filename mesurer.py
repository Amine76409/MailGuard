# Note l'outil COMPLET (regles + IA + liens), pas seulement l'IA.
# En francais, l'IA est toujours testee sur des messages qu'elle n'a pas appris.
import json

import analyse
import entrainer

fr = entrainer.charger_francais()
risques = entrainer.tester_francais(fr)
vraie_ia = analyse.lire_ia
scores = []
for texte, risque in zip(fr["texte"], risques):
    analyse.lire_ia = lambda *_, r=risque: (r, [])
    scores.append(analyse.analyser(texte)["score"])
analyse.lire_ia = vraie_ia

alertes = [s >= 35 for s in scores]
phishing = [a for a, l in zip(alertes, fr["label"]) if l == 1]
normaux = [a for a, l in zip(alertes, fr["label"]) if l == 0]
controle = [analyse.analyser(t)["score"] >= 35 for t in entrainer.lire_lignes("donnees/controle_fr.txt")]
mesures = {
    "phishing": len(phishing), "reperes": sum(phishing),
    "normaux": len(normaux) + len(controle), "fausses_alertes": sum(normaux) + sum(controle),
}
with open("mesures.json", "w", encoding="utf-8") as f:
    json.dump(mesures, f, indent=2)
print(mesures)
