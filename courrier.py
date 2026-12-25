# Lit un vrai fichier mail (.eml) : expediteur, tampons de securite, liens caches, pieces jointes.
import email
import hashlib
import re
from email import policy
from email.utils import parseaddr
from html.parser import HTMLParser

from regles import MARQUES, MOTIF_LIEN, deguisement, domaine_principal, est_officiel, lire_lien

DANGEREUX = {"exe", "scr", "js", "vbs", "bat", "cmd", "ps1", "jar", "msi", "com", "hta", "lnk", "iso", "img", "vhd"}
MEFIANCE = {"html", "htm", "zip", "rar", "7z", "docm", "xlsm", "pptm", "one", "svg"}
BLOCS = {"p", "div", "br", "tr", "li", "h1", "h2", "h3", "h4", "table", "ul", "ol", "blockquote"}
SEULES = {"br", "img", "input", "meta", "link", "hr"}


class LecteurHTML(HTMLParser):
    """Garde le texte visible et note ou se trouve chaque lien."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.texte, self.liens = "", []
        self.cache = []   # balises invisibles ouvertes
        self.ouvert = None

    def handle_starttag(self, balise, attributs):
        a = dict(attributs)
        style = (a.get("style") or "").replace(" ", "").lower()
        invisible = balise in ("style", "script", "head", "title") or "display:none" in style or "font-size:0" in style
        if (self.cache or invisible) and balise not in SEULES:
            self.cache.append(balise)
        if balise in BLOCS and self.texte and not self.texte.endswith("\n\n"):
            self.texte += "\n"
        if balise == "a" and a.get("href") and not self.cache:
            self.ouvert = (len(self.texte), a["href"])

    def handle_endtag(self, balise):
        if self.cache:
            if balise in self.cache:
                while self.cache.pop() != balise:
                    pass
            return
        if balise == "a" and self.ouvert:
            debut, href = self.ouvert
            self.ouvert = None
            if self.texte[debut:].strip() == "":
                self.texte += "[image]"
            self.liens.append({"debut": debut, "fin": len(self.texte), "lien": href})
        if balise in BLOCS and not self.texte.endswith("\n\n"):
            self.texte += "\n"

    def handle_data(self, donnees):
        if self.cache:
            return
        t = re.sub(r"\s+", " ", donnees)
        if t == " " and self.texte[-1:] in ("", "\n", " "):
            return
        self.texte += t


def ressemble_a_un_mail_brut(texte):
    # au moins 3 vrais en-tetes dans les 30 premieres lignes
    debut = "\n".join(texte.lstrip().split("\n")[:30])
    noms = {n.lower() for n in re.findall(r"^(From|To|Subject|Date|Received|Return-Path|Reply-To|Message-ID|MIME-Version|Delivered-To|Content-Type):", debut, re.M | re.I)}
    return "from" in noms and len(noms) >= 3


def lire_tampons(message):
    # SPF, DKIM et DMARC : le serveur qui a recu le mail a verifie l'expediteur
    # on lit seulement le PREMIER en-tete, les suivants peuvent etre inventes par l'arnaqueur
    ligne = str(message.get("Authentication-Results") or "").lower()
    tampons = {}
    for nom in ("spf", "dkim", "dmarc"):
        m = re.search(nom + r"\s*=\s*(\w+)", ligne)
        tampons[nom] = m.group(1) if m else "absent"
    return tampons


def morceau_texte(partie):
    try:
        return partie.get_content()
    except (LookupError, UnicodeDecodeError, KeyError, ValueError):
        return (partie.get_payload(decode=True) or b"").decode("utf-8", "replace")


