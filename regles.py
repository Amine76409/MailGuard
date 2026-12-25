# Les regles : elles expliquent POURQUOI un mail ou un lien est louche.
# Elles marchent en francais et en anglais.
import re
from urllib.parse import urlparse

# marque -> vrais domaines
MARQUES = {
    "paypal": ["paypal.com", "paypal.fr"],
    "amazon": ["amazon.com", "amazon.fr", "amazon.co.uk", "amazon.de", "amazonaws.com"],
    "netflix": ["netflix.com"],
    "microsoft": ["microsoft.com", "live.com", "office.com", "microsoftonline.com"],
    "office365": ["office.com", "microsoft.com"],
    "outlook": ["outlook.com", "live.com", "office.com"],
    "apple": ["apple.com"],
    "icloud": ["icloud.com", "apple.com"],
    "google": ["google.com", "google.fr", "goo.gl"],
    "facebook": ["facebook.com", "fb.com"],
    "instagram": ["instagram.com"],
    "whatsapp": ["whatsapp.com"],
    "dropbox": ["dropbox.com"],
    "laposte": ["laposte.fr", "laposte.net"],
    "colissimo": ["colissimo.fr", "laposte.fr"],
    "chronopost": ["chronopost.fr"],
    "mondialrelay": ["mondialrelay.fr", "mondialrelay.com"],
    "ameli": ["ameli.fr"],
    "impots": ["impots.gouv.fr"],
    "antai": ["antai.gouv.fr"],
    "vinted": ["vinted.fr", "vinted.com"],
    "leboncoin": ["leboncoin.fr"],
    "labanquepostale": ["labanquepostale.fr"],
    "creditagricole": ["credit-agricole.fr", "credit-agricole.com"],
    "bnpparibas": ["bnpparibas", "bnpparibas.com", "bnpparibas.net"],
    "boursobank": ["boursobank.com", "boursorama.com"],
    "societegenerale": ["societegenerale.fr", "societegenerale.com"],
    "steam": ["steampowered.com", "steamcommunity.com"],
    "discord": ["discord.com", "discord.gg"],
    "github": ["github.com", "github.io"],
    "linkedin": ["linkedin.com"],
}

MARQUES.update({
    "free": ["free.fr"], "orange": ["orange.fr", "orange.com"], "sfr": ["sfr.fr"], "bouyguestelecom": ["bouyguestelecom.fr"],
    "netflix": ["netflix.com"], "disneyplus": ["disneyplus.com"], "spotify": ["spotify.com"], "booking": ["booking.com"],
    "airbnb": ["airbnb.fr", "airbnb.com"], "ulys": ["ulys.com"], "sanef": ["sanef.com"], "critair": ["certificat-air.gouv.fr"],
    "caf": ["caf.fr"], "carsat": ["carsat.fr"], "edf": ["edf.fr"], "engie": ["engie.fr"], "sncf": ["sncf-connect.com", "sncf.com"],
    "caissedepargne": ["caisse-epargne.fr"], "banquepopulaire": ["banquepopulaire.fr"], "creditmutuel": ["creditmutuel.fr"],
    "revolut": ["revolut.com"], "binance": ["binance.com"], "fedex": ["fedex.com"], "dhl": ["dhl.com", "dhl.fr"], "ups": ["ups.com"],
    "franceconnect": ["franceconnect.gouv.fr"], "antai": ["antai.gouv.fr"], "amendes": ["amendes.gouv.fr"], "tiktok": ["tiktok.com"],
})
# noms courts ou mots courants : ils doivent etre seuls entre deux tirets/points ET avec un mot piege
COURTS = {"free", "orange", "sfr", "caf", "edf", "ups", "dhl", "sncf", "apple", "booking", "steam", "ulys", "impots", "amendes", "google", "antai", "ameli"}

RACCOURCISSEURS = {"bit.ly", "tinyurl.com", "t.co", "is.gd", "cutt.ly", "rb.gy", "ow.ly", "goo.gl", "tiny.cc", "shorturl.at"}
FINS_LOUCHES = {"top", "xyz", "icu", "tk", "ml", "ga", "cf", "gq", "click", "work", "buzz", "rest", "zip", "mov", "cam", "sbs", "cfd"}
# domaines ou n'importe qui peut creer une page
HEBERGEURS = ("000webhostapp.com", "weebly.com", "wixsite.com", "web.app", "firebaseapp.com", "vercel.app",
              "netlify.app", "pages.dev", "github.io", "workers.dev", "herokuapp.com", "webwave.dev",
              "web.core.windows.net", "sites.google.com", "docs.google.com", "forms.gle")
FINS_DOUBLES = {"co.uk", "co.jp", "com.br", "com.au", "co.in", "gouv.fr", "com.fr", "co.za", "com.tr"}
MOTS_LIEN = ["reglement", "regularis", "suivi", "client", "support", "espace", "service", "login", "signin", "verify", "verif", "secure", "account", "compte", "update", "confirm", "connexion",
             "paiement", "banking", "password", "wallet", "suspend", "livraison", "amende", "remboursement"]

