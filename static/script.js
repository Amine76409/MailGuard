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
const niveau = (s) => (s >= 65 ? "danger" : s >= 35 ? "suspect" : "ok");
let dernier = null; // le dernier resultat, pour le rapport
let numero = 0; // pour ignorer une vieille reponse

// ---------- Mode clair ou sombre ----------
function changerTheme(t) {
  document.documentElement.dataset.theme = t;
  $("theme").textContent = t === "sombre" ? "Mode clair" : "Mode sombre";
}
$("theme").onclick = () => {
  const t = document.documentElement.dataset.theme === "sombre" ? "clair" : "sombre";
  changerTheme(t);
  try { localStorage.setItem("theme", t); } catch { /* tant pis, il faudra recliquer la prochaine fois */ }
};
changerTheme(document.documentElement.dataset.theme);

// ---------- Pages ----------
function changerPage() {
  const nom = ["entrainer", "fiabilite"].includes(location.hash.slice(1)) ? location.hash.slice(1) : "analyser";
  for (const p of ["analyser", "entrainer", "fiabilite"]) $(p).hidden = p !== nom;
  document.querySelectorAll("nav a").forEach((a) => a.toggleAttribute("aria-current", a.hash === "#" + nom));
  if (nom !== "analyser") allumer(false);
  scrollTo(0, 0);
}
addEventListener("hashchange", changerPage);

// ---------- Lettre surlignee ----------
// Ecrit le texte dans une zone, avec un <mark> sur chaque passage louche
function surligner(zone, r, numeros) {
  zone.replaceChildren();
  const pires = new Set(r.liens.filter((l) => l.score >= 35).map((l) => l.hote));
  let position = 0;
  for (const p of [...r.surligne].sort((a, b) => a.debut - b.debut || b.fin - a.fin)) {
    if (p.debut < position || p.fin <= p.debut) continue; // deja surligne
    zone.append(r.texte.slice(position, p.debut));
    const m = balise("mark", r.texte.slice(p.debut, p.fin), p.type);
    if (p.type === "lien" && [...pires].some((h) => p.titre.endsWith(h))) m.classList.add("mauvais");
    m.dataset.type = p.type;
    m.title = p.titre;
    if (numeros[p.type] && (p.type !== "lien" || m.classList.contains("mauvais"))) m.append(balise("sup", numeros[p.type]));
    zone.append(m);
    position = p.fin;
  }
  zone.append(r.texte.slice(position));
}
