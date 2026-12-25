// Raccourci pour trouver un element
const $ = (id) => document.getElementById(id);
const pause = (ms) => new Promise((r) => setTimeout(r, ms));
const calme = matchMedia("(prefers-reduced-motion: reduce)").matches;

const EXEMPLES = {
  colis: "Bonjour cher client,\n\nVotre colis est en attente dans notre centre de tri : des frais de livraison de 1,99 € sont à payer.\n\nDernier avis : cliquez ici sous 24h pour choisir un nouveau créneau.\ncolissimo-suivi-colis.top/paiement\n\nLe service client",
  parent: "Coucou maman, mon téléphone est tombé dans l'eau, c'est mon nouveau numéro. Écris-moi sur WhatsApp, c'est urgent, je dois payer une facture aujourd'hui.",
  lien: "https://netflix.com.compte-verif.xyz/connexion?id=2291",
};
const PHRASES = { "Dangereux": "C'est sûrement une arnaque.", "Suspect": "Méfie-toi de ce message.", "Rien de louche": "Rien de louche ici." };
const CONSEILS = {
  "Dangereux": "Ne clique pas, ne réponds pas.",
  "Suspect": "Vérifie sur le site officiel, sans passer par ce message.",
  "Rien de louche": "Aucun signe connu d'arnaque. Reste quand même attentif.",
};

// Cree une balise avec du texte (textContent = pas de code cache dans le mail)
function balise(nom, texte, classe) {
  const e = document.createElement(nom);
  if (texte !== undefined && texte !== null) e.textContent = texte;
  if (classe) e.className = classe;
  return e;
}
