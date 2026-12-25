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

    def test_normaux(self):
        for l in ("https://www.orange.fr", "https://boutique.orange.fr/x", "https://pineapple.com", "https://www.impots.gouv.fr",
                  "https://ytrack.learn.ynov.com", "https://github.com/a/b", "https://www.auchan.fr", "https://upstream.dev", "https://theosugier.vercel.app"):
            self.assertLess(analyse.analyser_lien(l)["score"], 35, l)

    def test_trouver(self):
        t = "va sur free-paiement.site, ou www.a.fr/x. mais pas jean@free.fr ni fichier.txt ni v1.2"
        self.assertEqual([m.group().rstrip(".,") for m in MOTIF_LIEN.finditer(t)], ["free-paiement.site", "www.a.fr/x"])

    def test_deguise(self):
        self.assertTrue(courrier.lien_deguise("www.paypal.com", "http://x.top"))
        self.assertFalse(courrier.lien_deguise("paypal.com", "https://www.paypal.com/a"))
        self.assertFalse(courrier.lien_deguise("Clique ici", "http://x.top"))


class TestTextes(unittest.TestCase):
    def test_arnaques(self):
        for t in ("Votre compte a été suspendu. Confirmez votre mot de passe sous 24h.",
                  "J'ai piraté votre ordinateur, envoyez 500 € en bitcoin.",
                  "Maman, j'ai changé de numéro, écris-moi sur WhatsApp"):
            self.assertGreaterEqual(analyse.analyser(t)["score"], 35, t)

    def test_surlignage_dans_le_texte(self):
        r = analyse.analyser("  Cher client,\r\nCliquez ici sous 24h : http://a.top/login ")
        for s in r["surligne"]:
            self.assertTrue(0 <= s["debut"] < s["fin"] <= len(r["texte"]))


if __name__ == "__main__":
    unittest.main()
