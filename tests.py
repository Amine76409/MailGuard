# Lance avec : python tests.py
import unittest

import analyse
import courrier
from regles import MOTIF_LIEN


def titres(r):
    return {x["titre"] for x in r["raisons"]} | {x["titre"] for l in r["liens"] for x in l["raisons"]}


def exemple(nom):
    with open(f"donnees/exemples/{nom}.eml", "rb") as f:
        return analyse.analyser_fichier(f.read())


class TestFichiers(unittest.TestCase):
    def test_faux_paypal(self):
        r = exemple("faux-paypal")
        self.assertGreaterEqual(r["score"], 90)
        for t in ("Expéditeur déguisé", "Lien déguisé", "Réponse envoyée ailleurs", "Expéditeur non prouvé (DMARC)", "Double extension"):
            self.assertIn(t, titres(r))
        self.assertNotIn("tarte", r["texte"])  # le texte invisible est ignore
        lien = next(s for s in r["surligne"] if s["type"] == "lien")
        self.assertEqual(r["texte"][lien["debut"]:lien["fin"]], "www.paypal.com/fr/connexion")

    def test_vrai_mail(self):
        self.assertLess(exemple("vrai-mail")["score"], 20)

    def test_fichier_abime(self):
        for octets in (b"", b"\xff\xfe\x00", b"From: a\nContent-Type: multipart/mixed\n\nx",
                       b"From: a@b.fr\nContent-Type: text/plain; charset=inconnu\n\nbonjour", b"Content-Type: text/html\n\n<a href='http://[x'>y</a></p></div>"):
            analyse.analyser_fichier(octets)  # ne doit pas planter

    def test_mail_brut_colle(self):
        with open("donnees/exemples/faux-paypal.eml", encoding="utf-8") as f:
            self.assertGreaterEqual(analyse.analyser(f.read())["score"], 90)


class TestLiens(unittest.TestCase):
    def test_dangereux(self):
        for l in ("http://paypa1-secure.com/login", "free-paiement.site", "https://facebook.com.login-verif.ru", "http://google.com@evil.top/"):
            self.assertGreaterEqual(analyse.analyser_lien(l)["score"], 65, l)
        self.assertGreaterEqual(analyse.analyser_lien("https://amende-gouv.info/payer")["score"], 35)

