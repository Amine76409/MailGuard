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

# (nom, points, titre, explication, motif)
REGLES_TEXTE = [
    ("urgence", 28, "Ton urgent", "Il te presse pour que tu ne réfléchisses pas.",
     r"\burgent\w*|\bimmédiatement|\bimmediately|\bimmediate action|sous (?:24|48|72) ?h(?:eures)?|within \d+ hours|dernier (?:rappel|avis|avertissement)|final (?:notice|warning)|dans les plus brefs délais|as soon as possible|expire (?:aujourd'hui|dans|bientôt)|expires? (?:today|soon)|dès maintenant"),
    ("menace", 30, "Menace", "Il fait peur : compte bloqué, amende, poursuites.",
     r"(?:compte|accès|abonnement|carte)[^.\n]{0,40}(?:suspendu|bloqué|limité|désactivé|clôturé|fermé)\w*|account[^.\n]{0,40}(?:suspended|locked|limited|disabled|closed|terminated|deactivated)|poursuites? (?:judiciaires?|pénales?)|legal action|activité (?:inhabituelle|suspecte)|(?:unusual|suspicious) (?:sign-in |login )?activity|majoration|amende[^.\n]{0,30}(?:impayée|majorée|en attente|régl)|(?:ligne|accès|service) sera (?:coupée?|suspendue?|résiliée?|bloquée?)|facture impayée|dernier rappel avant"),
    ("secret", 34, "Demande d'infos privées", "Aucun vrai service ne demande ça par mail.",
     r"(?:confirme[rz]?|vérifie[rz]?|saisi\w+|renseigne[rz]?|communique[rz]?|envoye[rz]?|mettre à jour|mettez à jour)[^.\n]{0,45}(?:mot de passe|identifiants?|coordonnées bancaires|carte bancaire|numéro de carte|code (?:secret|sms|de sécurité)|moyen de paiement|informations? (?:personnelles|bancaires|de paiement))|(?:confirm|verify|update|enter|provide|send)[^.\n]{0,45}(?:password|credentials|bank(?:ing)? (?:details|account)|credit card|card number|billing (?:info\w*|details)|payment (?:info\w*|details|method)|personal info\w*|your (?:account|identity))"),
    ("argent", 24, "Argent facile", "Gain, héritage ou remboursement surprise.",
     r"vous avez (?:été sélectionné|gagné)\w*|you(?:'ve| have)? (?:won|been selected)|\bhéritage|\binheritance|\bloterie|\blottery|remboursement (?:de|en attente|disponible)|\brefund\b|million (?:us )?(?:dollars|euros|usd)|million united states dollars|carte cadeau|gift cards?|crypto[^.\n]{0,30}(?:doubl|gain|profit)|gains? garantis?"),
    ("clic", 14, "Pousse à cliquer", "Il veut que tu passes par son lien.",
     r"clique[rz]? (?:ici|sur (?:le|ce) (?:lien|bouton))|click (?:here|below|the link|on the link)|(?:suivre|suivez) (?:le|ce) lien|follow the link|via (?:le|ce) lien|log ?in here"),
    ("livraison", 16, "Faux colis possible", "Une arnaque très fréquente : petits frais à payer.",
     r"(?:colis|livraison)[^.\n]{0,60}(?:frais|attente|échou\w+|suspendu|douane|reprogramm\w+)|(?:package|parcel|delivery)[^.\n]{0,60}(?:fee|failed|pending|customs|on hold|reschedul\w+)|(?:colis|livraison)[^.\n]{0,60}(?:n'a pas pu|n'avons pas pu|non livré|instance|adresse (?:incomplète|incorrecte))|frais de (?:douane|livraison|port)[^.\n]{0,30}(?:régler|payer|impayés)"),
    ("anonyme", 8, "Ne connaît pas ton nom", "Un vrai service met souvent ton nom.",
     r"cher(?:\(e\))? client(?:\(e\))?|chère cliente|cher utilisateur|dear (?:customer|user|client|sir|valued|friend|beneficiary|member)|madame, monsieur"),
    ("proche", 40, "Faux proche ou faux patron", "Appelle la personne sur son vrai numéro pour vérifier.",
     r"(?:maman|papa)[^.\n]{0,60}(?:nouveau numéro|téléphone (?:est )?(?:cassé|perdu)|écris[- ]moi)|(?:nouveau|changé de) numéro[^.\n]{0,50}whatsapp|(?:mon|ce) (?:téléphone|portable) est (?:cassé|tombé)|ach[eè]te\w*[^.\n]{0,40}(?:cartes? (?:cadeau|pcs)|coupons? (?:pcs|transcash|neosurf))|coupons? (?:pcs|transcash|neosurf)"),
    ("compte_perso", 26, "Changement de RIB", "Vérifie toujours un nouveau RIB par téléphone.",
     r"(?:nouveau|changement de|modification d[eu]) (?:rib|coordonnées bancaires|compte bancaire)|nouvelles coordonnées bancaires|new bank (?:account|details)"),
    ("chantage", 45, "Chantage", "C'est du bluff envoyé à des milliers de gens. Ne paie pas.",
     r"(?:j'ai|nous avons) (?:piraté|enregistré|filmé)|(?:votre|ta) webcam|\bbitcoins?\b[^.\n]{0,60}(?:envoye|vers|payer|transf)|i (?:have )?(?:hacked|recorded) you|your webcam|pédopornograph\w+|brigade de protection des mineurs"),
    ("piece", 18, "Pousse à ouvrir une pièce jointe", "Une pièce jointe peut contenir un virus.",
     r"(?:ouvr\w+|télécharge\w*|consulte\w*)[^.\n]{0,30}(?:pièce jointe|fichier joint|document joint|bon de)|(?:open|download|see)[^.\n]{0,25}attach(?:ment|ed)"),
    ("discret", 22, "Demande de garder le secret", "Il veut t'empêcher d'en parler à quelqu'un.",
     r"strictement confidentiel|(?:strictly|highly) confidential|n'en parle[rz]? à personne|keep this (?:secret|confidential|between us)|discrétion absolue"),
]

# un lien complet, ou juste un nom de site comme "free-paiement.site" (mais pas une adresse mail)
FINS = ("com|fr|net|org|eu|info|biz|site|online|shop|store|live|app|dev|io|co|me|be|ch|ca|uk|de|es|it|ru|cn|pro|club|space|website|"
        "tech|link|support|services|center|gouv\\.fr|" + "|".join(sorted(FINS_LOUCHES)))
MOTIF_LIEN = re.compile(r"(?:https?://|www\.)[^\s<>\"'\])»]+"
                        r"|(?<![\w@.\-/])(?:[a-z0-9\-]+\.)+(?:" + FINS + r")(?![\w@\-])(?:/[^\s<>\"'\])»]*)?", re.I)


