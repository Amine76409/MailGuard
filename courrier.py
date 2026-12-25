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


def lire_mail(octets):
    m = email.message_from_bytes(octets, policy=policy.default)
    nom, adresse = parseaddr(str(m.get("From") or ""))
    _, reponse = parseaddr(str(m.get("Reply-To") or ""))

    html = m.get_body(preferencelist=("html",))
    simple = m.get_body(preferencelist=("plain",))
    liens = []
    if html is not None:
        lecteur = LecteurHTML()
        lecteur.feed(str(morceau_texte(html)))
        lecteur.close()
        # on enleve les blancs du debut, et on decale les liens d'autant
        decale = len(lecteur.texte) - len(lecteur.texte.lstrip())
        texte = lecteur.texte.strip()
        liens = [{**l, "debut": max(0, l["debut"] - decale), "fin": min(len(texte), l["fin"] - decale)} for l in lecteur.liens]
    else:
        texte = str(morceau_texte(simple)).strip() if simple is not None else ""

    pieces = []
    for p in m.iter_attachments():
        contenu = p.get_payload(decode=True) or b""
        pieces.append({"nom": p.get_filename() or "sans nom", "taille": len(contenu), "sha256": hashlib.sha256(contenu).hexdigest()})

    return {
        "nom": nom, "adresse": adresse.lower(), "reponse": reponse.lower(), "objet": str(m.get("Subject") or ""),
        "a": str(m.get("To") or ""), "date": str(m.get("Date") or ""), "tampons": lire_tampons(m), "brut": True,
        "texte": texte.replace("\r", ""), "liens": liens, "pieces": pieces,
    }


def lire_copie(texte):
    """Un mail copie a la main, avec « De : ... » en haut. Renvoie None sinon."""
    debut = texte[:600]
    de = re.search(r"^\s*(?:de|from|exp[ée]diteur)\s*:\s*(.+)$", debut, re.I | re.M)
    if not de or "@" not in de.group(1):
        return None
    adresse = re.search(r"[\w.+\-]+@[\w.\-]+\w", de.group(1))
    if not adresse:
        return None
    objet = re.search(r"^\s*(?:objet|sujet|subject)\s*:\s*(.+)$", debut, re.I | re.M)
    reponse = re.search(r"^\s*(?:répondre à|reply-to)\s*:\s*\S*?([\w.+\-]+@[\w.\-]+\w)", debut, re.I | re.M)
    nom = de.group(1).replace(adresse.group(), "").strip(" <>()\"'")
    return {"nom": nom, "adresse": adresse.group().lower(), "reponse": reponse.group(1).lower() if reponse else "",
            "objet": objet.group(1).strip() if objet else "", "a": "", "date": "", "tampons": {}, "brut": False,
            "texte": texte, "liens": [], "pieces": []}


def regles_enveloppe(c):
    """Les raisons qui viennent de l'expediteur et des pieces jointes."""
    raisons = []

    def ajoute(points, titre, detail):
        raisons.append({"points": points, "titre": titre, "detail": detail, "type": "enveloppe"})

    hote = c["adresse"].split("@")[-1]
    dom = domaine_principal(hote)
    if hote:
        copie = deguisement(hote)
        nom = re.sub(r"[^a-z0-9 ]", "", c["nom"].lower())
        colle = nom.replace(" ", "")
        marque = next((m for m in MARQUES if (m in nom.split() or (len(m) >= 6 and m in colle))), None)
        dans_nom = re.search(r"@([\w.\-]+\w)", c["nom"])
        if copie:
            ajoute(60, "Expéditeur déguisé", f"L'adresse finit par {dom}. Le vrai {copie[0]} utilise {copie[1]}.")
        elif marque and not est_officiel(hote):
            ajoute(50, "Faux nom d'expéditeur", f"Il se présente comme « {c['nom']} », mais son adresse finit par {dom}.")
        if dans_nom and domaine_principal(dans_nom.group(1).lower()) != dom:
            ajoute(45, "Adresse cachée dans le nom", f"Le nom affiche {dans_nom.group(1)}, mais le mail vient de {dom}.")
    if c["reponse"] and hote and domaine_principal(c["reponse"].split("@")[-1]) != dom:
        ajoute(28, "Réponse envoyée ailleurs", f"Si tu réponds, ça part chez {c['reponse'].split('@')[-1]}, pas chez {dom}.")

    t = c["tampons"]
    if t.get("dmarc") == "fail":
        ajoute(45, "Expéditeur non prouvé (DMARC)", f"La vérification a échoué : rien ne prouve que ce mail vient de {dom}.")
    elif t.get("spf") in ("fail", "softfail"):
        ajoute(26, "Serveur non autorisé (SPF)", f"Le serveur qui a envoyé ce mail n'est pas dans la liste de {dom}.")
    if t.get("dkim") == "fail":
        ajoute(20, "Signature cassée (DKIM)", "Le mail a été modifié, ou la signature est fausse.")

    for p in c["pieces"]:
        morceaux = p["nom"].lower().split(".")
        fin = morceaux[-1] if len(morceaux) > 1 else ""
        if fin in DANGEREUX:
            ajoute(65, "Pièce jointe dangereuse", f"« {p['nom']} » est un programme. Ne l'ouvre pas.")
        elif fin in MEFIANCE:
            ajoute(25, "Pièce jointe à risque", f"Un fichier .{fin} peut cacher une fausse page ou un virus.")
        if len(morceaux) > 2 and fin in DANGEREUX | MEFIANCE and morceaux[-2] in ("pdf", "doc", "docx", "jpg", "png", "xls", "xlsx"):
            ajoute(25, "Double extension", f"« {p['nom']} » se fait passer pour un .{morceaux[-2]}.")
    return raisons


def lien_deguise(affiche, vrai):
    """Vrai si le texte montre un site et que le lien va sur un autre."""
    m = MOTIF_LIEN.fullmatch(affiche.strip())
    if not m:
        return None
    montre, va = lire_lien(m.group())[2], lire_lien(vrai)[2]
    if montre and va and domaine_principal(montre) != domaine_principal(va):
        return domaine_principal(montre), domaine_principal(va)
    return None
