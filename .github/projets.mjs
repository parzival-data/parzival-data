// Récrit dans README.md la grille des projets, entre les deux repères « projets ».
// Un projet public se présente lui-même dans son fichier .github/profil.json :
//   { "titre": "…", "description": "…", "etat": "Version {version}", "liens": [{ "texte": "…", "url": "https://…" }], "alt": "…" }
// {version} devient le numéro de la dernière version publiée. "afficher": false retire le projet de la page.
// Un projet dont le dépôt est privé se présente à la main dans .github/cartes.json, qui donne aussi l'ordre.
// Un nouveau projet public s'ajoute seul, à la fin. Sans fiche, il apparaît avec son nom et sa description GitHub.
// Un projet nommé dans "en_attente" (.github/cartes.json) n'apparaît que lorsqu'il a sa fiche.
// L'image est images/carte-<nom>.svg, et carte-<nom>-fixe.svg sans animation s'il existe.
// Seuls les dépôts publics sont lus. À la moindre erreur, README.md reste tel quel.
import { existsSync, readFileSync, writeFileSync } from 'node:fs';

const COMPTE = process.env.GITHUB_REPOSITORY_OWNER, API = process.env.API ?? 'https://api.github.com';
const DEBUT = '<!-- projets : écrit par .github/projets.mjs, ne pas modifier ici -->', FIN = '<!-- /projets -->';
const entetes = { accept: 'application/vnd.github+json', ...(process.env.JETON && { authorization: `Bearer ${process.env.JETON}` }) };

async function lire(chemin, absentPermis = false) {
  const r = await fetch(API + chemin, { headers: entetes, signal: AbortSignal.timeout(20000) });
  if (r.status === 404 && absentPermis) return null;
  if (!r.ok) throw new Error(`GitHub répond ${r.status} pour ${chemin}`);
  return r.json();
}

const propre = t => String(t).replace(/\s+/g, ' ').trim().replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]);

function verifier(nom, f) {
  const refus = m => { throw new Error(`${nom}, fiche du projet : ${m}`); };
  for (const [champ, max] of [['titre', 60], ['description', 360], ['etat', 80], ['alt', 200]]) {
    if (f[champ] === undefined && champ !== 'titre' && champ !== 'description') continue;
    if (typeof f[champ] !== 'string' || !f[champ].trim() || f[champ].length > max) refus(`« ${champ} » doit être un texte de ${max} caractères au plus`);
  }
  for (const l of f.liens ?? []) if (typeof l.texte !== 'string' || !/^https:\/\//.test(l.url)) refus('chaque lien demande « texte » et une « url » en https');
}

async function carte(d) {
  const fichier = await lire(`/repos/${COMPTE}/${d.name}/contents/.github/profil.json`, true);
  const fiche = fichier && JSON.parse(Buffer.from(fichier.content, 'base64').toString('utf8'));
  if (fiche?.afficher === false || (!fiche && main.en_attente?.includes(d.name))) return null;
  if (fiche) verifier(d.name, fiche);
  const { titre = d.name, description = d.description ?? '', alt, liens } = fiche ?? {};
  let etat = fiche?.etat ?? '';
  if (etat.includes('{version}')) {
    const derniere = await lire(`/repos/${COMPTE}/${d.name}/releases/latest`, true);
    if (!derniere) throw new Error(`${d.name} : « {version} » demandé, mais aucune version publiée`);
    etat = etat.replaceAll('{version}', derniere.tag_name.replace(/^v/, ''));
  }
  return dessiner(d.name, { titre, description, etat, liens, alt }, d.html_url);
}

function dessiner(nom, { titre, description, etat, liens = [], alt = titre }, depot) {
  const image = `images/carte-${nom}.svg`, fixe = `images/carte-${nom}-fixe.svg`;
  const img = `<img src="${image}" width="100%" alt="${propre(alt)}">`;
  const dessin = existsSync(fixe) ? `<picture><source media="(prefers-reduced-motion: reduce)" srcset="${fixe}">${img}</picture>` : img, lien = liens[0]?.url ?? depot;
  const bas = [etat && `<b>${propre(etat)}</b>`, ...liens.map(l => `<a href="${propre(l.url)}">${propre(l.texte)}</a>`), depot && `<a href="${depot}">Code public</a>`];
  return ['    <td width="50%" valign="top">',
    existsSync(image) && `      ${lien ? `<a href="${propre(lien)}">${dessin}</a>` : dessin}`,
    `      <h3>${propre(titre)}</h3>`,
    description && `      <p>${propre(description)}</p>`,
    `      <p>${bas.filter(Boolean).join(' · ')}</p>`,
    '    </td>'].filter(Boolean).join('\n');
}

const depots = [];
for (let page = 1; ; page++) {
  // Cette adresse ne renvoie que les dépôts publics, quel que soit le jeton.
  const lot = await lire(`/users/${COMPTE}/repos?per_page=100&page=${page}`);
  depots.push(...lot);
  if (lot.length < 100) break;
}
const publics = depots.filter(d => d.private === false && !d.fork && !d.archived && d.name !== COMPTE)
  .sort((a, b) => b.created_at.localeCompare(a.created_at)); // le plus récent d'abord

const main = JSON.parse(readFileSync('.github/cartes.json', 'utf8')), trouvees = new Map();
for (const d of publics) { const c = await carte(d); if (c) trouvees.set(d.name, c); }
if (!trouvees.size) throw new Error('Aucun projet public trouvé : page laissée telle quelle');
for (const [nom, f] of Object.entries(main.cartes)) { verifier(nom, f); trouvees.set(nom, dessiner(nom, f)); }
const noms = [...main.ordre.filter(n => trouvees.has(n)), ...[...trouvees.keys()].filter(n => !main.ordre.includes(n))];
const cartes = noms.map(n => trouvees.get(n));

// Un nombre impair de cases : la dernière se centre, pour ne pas laisser de trou.
if (cartes.length % 2) cartes.push(cartes.pop().replace('<td width="50%" valign="top">', '<td colspan="2" align="center">').replace('width="100%"', 'width="50%"'));
const lignes = [];
for (let i = 0; i < cartes.length; i += 2) lignes.push(`  <tr>\n${cartes.slice(i, i + 2).join('\n')}\n  </tr>`);
const readme = readFileSync('README.md', 'utf8'), a = readme.indexOf(DEBUT), b = readme.indexOf(FIN);
if (a < 0 || b < a) throw new Error('Repères « projets » introuvables dans README.md');
const nouveau = `${readme.slice(0, a)}${DEBUT}\n<table>\n${lignes.join('\n')}\n</table>\n${readme.slice(b)}`;
if (nouveau === readme) console.log('Déjà à jour');
else { writeFileSync('README.md', nouveau); console.log(`README.md mis à jour : ${cartes.length} projets`); }
