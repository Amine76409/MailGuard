# Détecteur de phishing

## Lancer

Double-clique sur `lancer.bat`, ou :

```
pip install -r requirements.txt
python app.py
```

Puis ouvre http://localhost:5001. La première fois, l'IA apprend pendant une à deux minutes.

Si le dossier `donnees` ne contient pas les fichiers `.gz`, lance d'abord `python preparer_donnees.py`.

## Vérifier un vrai mail

Télécharge le mail au format `.eml` (dans Gmail : les trois points, puis « Télécharger le message ») et glisse-le sur la page. L'outil lit alors l'expéditeur, les tampons SPF, DKIM et DMARC, les liens cachés et les pièces jointes.

## Les fichiers

| Fichier | Rôle |
|---|---|
| `regles.py` | les règles pour le texte et les liens |
| `courrier.py` | lit les fichiers `.eml` |
| `entrainer.py` | entraîne les trois IA et les note |
| `analyse.py` | mélange tout pour faire le score sur 100 |
| `app.py` | le site Flask |
| `mesurer.py` | note l'outil complet |
| `tests.py` | les tests automatiques |

## Résultats

- L'outil complet repère 215 arnaques françaises sur 296, avec 5 fausses alertes sur 698 messages normaux.
- L'IA est toujours notée sur des messages qu'elle n'a pas appris. Les copies presque pareilles restent du même côté.
- Les autres notes sont dans `notes.json`.

## Limites

- Les messages normaux français du test sont surtout des SMS traduits. Sur de vrais mails de commerçants, il y aura plus de fausses alertes.
- Un message très court, sans lien, est difficile à juger.
- Les tampons SPF, DKIM et DMARC sont lus dans le mail, pas recalculés.

## Données

- Mails anglais : https://github.com/rokibulroni/Phishing-Email-Dataset
- Messages français : https://github.com/Chloeyixin/french-phishing-corpus (Xin Yi, 2026 ; SMS sous licence CC-BY-4.0)
- Liens : https://github.com/ESDAUNG/PhishDataset
- `bons_mails_fr.txt`, `controle_fr.txt` et `entrainement.json` : écrits pour ce projet
