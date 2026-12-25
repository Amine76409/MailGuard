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
// Passer sur un indice eclaire les bons passages
function eclairer(type, oui) {
  document.querySelectorAll("#lecture mark").forEach((m) => m.classList.toggle("vu", oui && m.dataset.type === type && (type !== "lien" || m.classList.contains("mauvais"))));
}

// ---------- Lampe UV ----------
function allumer(oui) {
  document.body.classList.toggle("nuit", oui);
  $("uv").hidden = !oui;
  $("lampe").setAttribute("aria-pressed", oui);
  $("lampe").textContent = oui ? "Éteindre la lampe" : "Lampe UV";
  if (oui) $("uv").scrollTop = $("lecture").scrollTop;
}
function viser(e) {
  const c = $("uv").getBoundingClientRect();
  $("uv").style.setProperty("--x", e.clientX - c.left + "px");
  $("uv").style.setProperty("--y", e.clientY - c.top + "px");
}
$("lettre").addEventListener("pointermove", viser);
$("lecture").addEventListener("scroll", () => ($("uv").scrollTop = $("lecture").scrollTop));
$("lampe").onclick = () => {
  const oui = !document.body.classList.contains("nuit");
  // au clavier ou au doigt, on pose la lampe sur le premier indice
  const m = document.querySelector("#lecture mark");
  if (oui && m) {
    const a = m.getBoundingClientRect(), c = $("lecture").getBoundingClientRect();
    $("uv").style.setProperty("--x", a.left - c.left + a.width / 2 + "px");
    $("uv").style.setProperty("--y", a.top - c.top + 12 + "px");
  }
  allumer(oui);
};

// La lampe balaie la lettre de haut en bas
async function balayer(mien) {
  if (calme) return;
  document.body.classList.add("scan");
  $("uv").classList.add("balaie");
  allumer(true);
  await pause(350);
  const h = $("uv").clientHeight, duree = Math.min(1900, 900 + h * 1.6), debut = performance.now();
  await new Promise((fini) => {
    // un minuteur de secours, car l'animation s'arrete si l'onglet est cache
    const secours = setTimeout(fini, duree + 500);
    (function image(t) {
      const p = Math.min(1, Math.max(0, (t - debut) / duree));
      $("uv").style.setProperty("--b", -240 + (h + 240) * p + "px");
      $("barre").firstElementChild.style.width = p * 100 + "%"; // la barre suit la lampe
      if (p < 1 && mien === numero) requestAnimationFrame(image);
      else { clearTimeout(secours); fini(); }
    })(debut);
  });
  $("uv").classList.remove("balaie");
  document.body.classList.remove("scan");
  if (mien === numero) allumer(false);
}

// ---------- Resultat ----------
function afficherEnveloppe(e) {
  $("enveloppe").hidden = !e;
  $("pieces").hidden = !e?.pieces.length;
  if (!e) return;
  $("env-nom").textContent = e.nom || "Sans nom";
  $("env-adresse").textContent = e.adresse;
  $("env-reponse").textContent = e.reponse && e.reponse !== e.adresse ? "Réponse envoyée à " + e.reponse : "";
  $("env-objet").textContent = e.objet || "Sans objet";
  const d = new Date(e.date);
  $("env-date").textContent = e.date && !isNaN(d) ? d.toLocaleString("fr-FR", { dateStyle: "long", timeStyle: "short" }) : "";
  $("cachets").replaceChildren(...(e.brut ? ["spf", "dkim", "dmarc"] : []).map((n) => {
    const v = e.tampons[n], etat = v === "pass" ? "pass" : /fail/.test(v) ? "fail" : "absent";
    const c = balise("span", `${n.toUpperCase()} ${{ pass: "validé", fail: "refusé", absent: "absent" }[etat]}`, "cachet " + etat);
    c.title = { spf: "Le serveur a-t-il le droit d'envoyer pour ce domaine ?", dkim: "Le mail est-il signé et intact ?", dmarc: "Le propriétaire du domaine confirme-t-il l'envoi ?" }[n];
    return c;
  }));
  $("pieces").replaceChildren(...e.pieces.map((p) => {
    const li = balise("li", `Pièce jointe : ${p.nom} (${p.taille < 1024 ? p.taille + " octets" : Math.round(p.taille / 1024) + " Ko"})`);
    li.append(balise("code", "SHA-256 " + p.sha256));
    return li;
  }));
}

function afficherLien(l) {
  const d = balise("div", null, "radio"), t = balise("div", null, "tete"), u = balise("div", null, "url"), m = l.morceaux;
  t.append(balise("span", l.score >= 35 ? "Lien louche" : "Lien"), balise("span", `${l.score} sur 100`, niveau(l.score)));
  if (m.compte) u.append(m.protocole || "", balise("span", m.compte, "compte"), m.sous || "");
  else u.append((m.protocole || "") + (m.sous || ""));
  u.append(balise("b", m.domaine), m.chemin || "");
  d.append(t, u, balise("p", `Le vrai propriétaire du site, c'est la partie soulignée : ${m.domaine}. Le reste ne prouve rien.`, "note"));
  if (l.raisons.length) {
    const ul = balise("ul");
    l.raisons.forEach((x) => { const li = balise("li"); li.append(balise("b", x.titre), " : " + x.detail); ul.append(li); });
    d.append(ul);
  }
  return d;
}

function remplir(r) {
  const c = niveau(r.score);
  $("barre").className = "barre " + c;
  $("verdict").textContent = PHRASES[r.verdict];
  $("conseil").textContent = `Risque de ${r.score} sur 100. ${CONSEILS[r.verdict]}`;

  $("parties").replaceChildren(...r.parties.map((p) => {
    const d = balise("div", null, "partie");
    d.append(balise("span", p.nom));
    if (p.valeur === null) d.append(balise("em", { IA: "message trop court", Liens: "aucun lien", "Expéditeur": "inconnu, dépose le .eml" }[p.nom]));
    else {
      const b = balise("div"), i = balise("i");
      i.style.width = "0";
      setTimeout(() => (i.style.width = p.valeur + "%"), 30);
      b.append(i);
      d.append(b, balise("b", p.valeur));
    }
    return d;
  }));

  $("raisons").replaceChildren(...r.raisons.map((x) => {
    const li = balise("li"), d = balise("div");
    d.append(balise("b", x.titre), balise("span", x.detail));
    li.append(d);
    if (r.surligne.some((s) => s.type === x.type)) {
      li.className = "cible";
      li.onmouseenter = () => eclairer(x.type, true);
      li.onmouseleave = () => eclairer(x.type, false);
      li.onclick = () => document.querySelector(`#lecture mark[data-type="${x.type}"]`)?.scrollIntoView({ block: "center", behavior: calme ? "auto" : "smooth" });
    }
    return li;
  }));

  $("ia").replaceChildren();
  if (r.ia === null) $("ia").textContent = "Message trop court pour que l'IA ait un avis.";
  else {
    $("ia").append(r.genre === "lien" ? "D'après l'IA, la forme de ce lien ressemble à " : "D'après l'IA, les mots ressemblent à ", balise("b", r.ia + " %"), " à du phishing.");
    if (r.mots.length && r.ia >= 50) $("ia").append(" Ce qui pèse le plus : ", balise("b", r.mots.join(", ")), ".");
  }
  $("liens").replaceChildren(...(r.liens.length ? [balise("h3", r.liens.length > 1 ? "Radiographie des liens" : "Radiographie du lien")] : []), ...r.liens.map(afficherLien));
  $("faire").hidden = r.score < 35;
  choisirCas("non");
}

async function montrer(r, mien) {
  dernier = r;
  const numeros = {};
  r.raisons.forEach((x, i) => x.type && (numeros[x.type] ??= i + 1));
  surligner($("lecture"), r, numeros);
  surligner($("uv"), r, numeros);
  afficherEnveloppe(r.enveloppe);
  $("texte").hidden = true;
  $("lecture").hidden = false;
  $("lecture").scrollTop = 0;
  for (const id of ["bouton", "choisir", "essais"]) $(id).hidden = true;
  $("analyser").classList.add("fini");
  $("tete").hidden = false;
  $("verdict").textContent = "Analyse en cours…";
  $("conseil").textContent = "La lampe cherche les passages louches.";
  $("barre").className = "barre";
  $("barre").firstElementChild.style.width = "0";
  if (r.genre === "mail") await balayer(mien);
  if (mien !== numero) return;
  $("nouveau").hidden = false;
  $("lampe").hidden = r.genre !== "mail";
  $("resultat").hidden = $("suite").hidden = false;
  remplir(r);
  $("barre").firstElementChild.style.width = Math.max(1, r.score) + "%";
}

function recommencer() {
  numero++;
  allumer(false);
  $("analyser").classList.remove("fini");
  for (const id of ["tete", "resultat", "suite", "enveloppe", "pieces", "lecture", "nouveau", "lampe"]) $(id).hidden = true;
  for (const id of ["texte", "bouton", "choisir", "essais"]) $(id).hidden = false;
  $("bouton").disabled = false;
  $("erreur").textContent = "";
}
$("nouveau").onclick = () => { recommencer(); $("texte").value = ""; $("texte").focus(); };

// Envoie au serveur et affiche la reponse
async function demander(url, options) {
  const mien = ++numero;
  $("erreur").textContent = "";
  $("bouton").disabled = true;
  try {
    const rep = await fetch(url, options), r = await rep.json();
    if (mien !== numero) return;
    if (!rep.ok) $("erreur").textContent = r.erreur || "L'analyse n'a pas marché.";
    else await montrer(r, mien);
  } catch (e) {
    console.error(e);
    if (mien === numero) $("erreur").textContent = "Le serveur ne répond pas. Relance lancer.bat.";
  }
  $("bouton").disabled = false;
}
const analyser = () => demander("/analyser", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ texte: $("texte").value }) });
function envoyerFichier(f) {
  if (!f) return;
  location.hash = "analyser";
  recommencer();
  const d = new FormData();
  d.append("mail", f);
  demander("/fichier", { method: "POST", body: d });
}
$("bouton").onclick = analyser;
$("texte").onkeydown = (e) => { if (e.key === "Enter" && (e.ctrlKey || e.metaKey)) analyser(); };
$("fichier").onchange = () => { envoyerFichier($("fichier").files[0]); $("fichier").value = ""; };
document.querySelectorAll("[data-ex]").forEach((b) => (b.onclick = () => { $("texte").value = EXEMPLES[b.dataset.ex]; analyser(); }));
document.querySelectorAll("[data-fichier]").forEach((b) => (b.onclick = () => demander("/exemple/" + b.dataset.fichier)));

// Glisser-deposer un .eml n'importe ou
let dessus = 0;
const fichierGlisse = (e) => e.dataTransfer?.types.includes("Files");
addEventListener("dragenter", (e) => { if (fichierGlisse(e)) { dessus++; $("depot").hidden = false; } });
addEventListener("dragleave", (e) => { if (fichierGlisse(e) && --dessus <= 0) { dessus = 0; $("depot").hidden = true; } });
addEventListener("dragover", (e) => fichierGlisse(e) && e.preventDefault());
addEventListener("drop", (e) => { if (!fichierGlisse(e)) return; e.preventDefault(); dessus = 0; $("depot").hidden = true; envoyerFichier(e.dataTransfer.files[0]); });

// ---------- Que faire ----------
const site = (nom, url) => ({ nom, url });
const GESTES = {
  non: [["Ne réponds pas et ne clique sur rien."], ["Signale-le : un mail sur ", site("signal-spam.fr", "https://www.signal-spam.fr"), ", un SMS en le transférant au 33700, un faux site sur ", site("phishing-initiative.fr", "https://phishing-initiative.fr"), "."], ["Ensuite, supprime-le."]],
  clic: [["Ferme la page. N'écris rien dedans."], ["Si un fichier s'est téléchargé, ne l'ouvre pas et supprime-le."], ["Lance une analyse antivirus."], ["Garde le message comme preuve, puis signale-le sur ", site("signal-spam.fr", "https://www.signal-spam.fr"), "."]],
  donne: [["Mot de passe donné : change-le tout de suite, partout où tu l'utilises."], ["Carte ou banque : appelle ta banque pour faire opposition."], ["Garde des preuves : le message, l'adresse du site, des captures."], ["Va sur ", site("17cyber.gouv.fr", "https://17cyber.gouv.fr"), " pour être aidé gratuitement, et porte plainte si on t'a pris de l'argent."]],
};
function choisirCas(cas) {
  document.querySelectorAll("[data-cas]").forEach((b) => b.setAttribute("aria-pressed", b.dataset.cas === cas));
  $("gestes").replaceChildren(...GESTES[cas].map((morceaux) => {
    const li = balise("li");
    for (const m of morceaux) {
      if (typeof m === "string") { li.append(m); continue; }
      const a = balise("a", m.nom);
      a.href = m.url; a.target = "_blank"; a.rel = "noopener noreferrer";
      li.append(a);
    }
    return li;
  }));
}
document.querySelectorAll("[data-cas]").forEach((b) => (b.onclick = () => choisirCas(b.dataset.cas)));

// ---------- Rapport ----------
// on casse les liens (hxxp, [.]) pour que personne ne clique dessus
const desarmer = (l) => l.replace(/^http/i, "hxxp").replaceAll(".", "[.]");
$("copier").onclick = async () => {
  const r = dernier, l = [`Rapport du ${new Date().toLocaleString("fr-FR")}`, `Verdict : ${r.verdict}, ${r.score} sur 100`];
  if (r.enveloppe) l.push(`Expéditeur : ${r.enveloppe.nom} <${desarmer(r.enveloppe.adresse)}>`, `Objet : ${r.enveloppe.objet}`);
  if (r.raisons.length) l.push("", "Indices :", ...r.raisons.map((x) => `- ${x.titre} : ${x.detail}`));
  if (r.liens.length) l.push("", "Liens (désarmés) :", ...r.liens.map((x) => `- ${desarmer(x.lien)} (${x.score} sur 100)`));
  if (r.enveloppe?.pieces.length) l.push("", "Pièces jointes :", ...r.enveloppe.pieces.map((p) => `- ${p.nom}, SHA-256 ${p.sha256}`));
  try { await navigator.clipboard.writeText(l.join("\n")); $("copier").textContent = "Copié"; }
  catch { $("copier").textContent = "Copie impossible"; }
  setTimeout(() => ($("copier").textContent = "Copier le rapport"), 1500);
};
$("imprimer").onclick = () => print();

// ---------- Entrainement ----------
let jeu = null;
async function commencer() {
  $("jouer").disabled = $("rejouer").disabled = true;
  try {
    const messages = await (await fetch("/entrainement")).json();
    jeu = { messages, i: 0, moi: 0, machine: 0, rates: [] };
    $("jeu-debut").hidden = $("jeu-fin").hidden = true;
    $("jeu").hidden = false;
    poser();
  } catch { $("jouer").textContent = "Le serveur ne répond pas"; }
  $("jouer").disabled = $("rejouer").disabled = false;
}
function poser() {
  const m = jeu.messages[jeu.i];
  $("jeu-numero").textContent = `${m.canal}, message ${jeu.i + 1} sur ${jeu.messages.length}`;
  $("jeu-texte").textContent = m.texte;
  $("jeu-reponse").hidden = true;
  for (const id of ["vrai", "faux"]) { $(id).disabled = false; $(id).className = ""; }
}
function repondre(arnaque) {
  const m = jeu.messages[jeu.i], juste = arnaque === m.arnaque;
  if (juste) jeu.moi++; else jeu.rates.push(m);
  if (m.analyse.score >= 35 === m.arnaque) jeu.machine++;
  for (const id of ["vrai", "faux"]) $(id).disabled = true;
  $(m.arnaque ? "faux" : "vrai").className = "bon";
  if (!juste) $(arnaque ? "faux" : "vrai").className = "mal";
  if (m.arnaque) surligner($("jeu-texte"), m.analyse, {});
  const z = $("jeu-reponse");
  z.hidden = false;
  z.querySelector("h2").textContent = juste ? (m.arnaque ? "Bien vu, c'est une arnaque" : "Oui, c'est un vrai") : m.arnaque ? "Raté, c'était une arnaque" : "Raté, c'était un vrai";
  z.querySelector("h2").className = juste ? "ok" : "danger";
  z.querySelector("p").textContent = `${m.indice} La machine lui donne ${m.analyse.score} sur 100.`;
  $("suivant").textContent = jeu.i + 1 === jeu.messages.length ? "Voir mon score" : "Suivant";
  $("suivant").focus();
}
$("vrai").onclick = () => repondre(false);
$("faux").onclick = () => repondre(true);
$("suivant").onclick = () => {
  if (++jeu.i < jeu.messages.length) return poser();
  $("jeu").hidden = true;
  $("jeu-fin").hidden = false;
  const d = jeu.moi - jeu.machine;
  $("jeu-fin").querySelector("h1").textContent = d > 0 ? "Tu bats la machine" : d === 0 ? "Égalité avec la machine" : "La machine gagne";
  $("tableau").replaceChildren(...[["Toi", jeu.moi], ["La machine", jeu.machine]].map(([nom, n]) => { const x = balise("div", nom); x.append(balise("b", `${n}/${jeu.messages.length}`)); return x; }));
  const passees = jeu.rates.filter((m) => m.arnaque).length;
  $("jeu-conseil").textContent = passees ? `Tu as laissé passer ${passees} arnaque${passees > 1 ? "s" : ""}. Regarde toujours la fin du nom de domaine avant de cliquer.` : jeu.rates.length ? "Aucune arnaque ne t'a eu. Tu es juste un peu trop méfiant." : "Aucune erreur. Fais tester tes parents.";
};
$("jouer").onclick = $("rejouer").onclick = commencer;

changerPage();
