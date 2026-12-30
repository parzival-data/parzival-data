// Récrit dans README.md les cartes des projets publics, entre les deux repères « projets-publics ».
// Chaque projet se présente lui-même dans son fichier .github/profil.json :
//   { "titre": "…", "description": "…", "etat": "Expérimental, version {version}", "liens": [{ "texte": "…", "url": "https://…" }], "alt": "…" }
// {version} devient le numéro de la dernière version publiée. "afficher": false retire le projet de la page.
// L'image est images/carte-<nom du dépôt>.svg, ici. Un projet sans fiche apparaît avec son nom et sa description GitHub.
// Seuls les dépôts publics sont lus. À la moindre erreur, README.md reste tel quel.
import { existsSync, readFileSync, writeFileSync } from 'node:fs';

const COMPTE = process.env.GITHUB_REPOSITORY_OWNER, API = process.env.API ?? 'https://api.github.com';
const DEBUT = '<!-- projets-publics : écrit par .github/projets.mjs, ne pas modifier ici -->', FIN = '<!-- /projets-publics -->';
const entetes = { accept: 'application/vnd.github+json', ...(process.env.JETON && { authorization: `Bearer ${process.env.JETON}` }) };

async function lire(chemin, absentPermis = false) {
  const r = await fetch(API + chemin, { headers: entetes, signal: AbortSignal.timeout(20000) });
  if (r.status === 404 && absentPermis) return null;
  if (!r.ok) throw new Error(`GitHub répond ${r.status} pour ${chemin}`);
  return r.json();
}

const propre = t => String(t).replace(/\s+/g, ' ').trim().replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]);

function verifier(nom, f) {
  const refus = m => { throw new Error(`${nom}, .github/profil.json : ${m}`); };
  for (const [champ, max] of [['titre', 60], ['description', 300], ['etat', 80], ['alt', 200]]) {
    if (f[champ] === undefined && champ !== 'titre' && champ !== 'description') continue;
    if (typeof f[champ] !== 'string' || !f[champ].trim() || f[champ].length > max) refus(`« ${champ} » doit être un texte de ${max} caractères au plus`);
  }
  for (const l of f.liens ?? []) if (typeof l.texte !== 'string' || !/^https:\/\//.test(l.url)) refus('chaque lien demande « texte » et une « url » en https');
}

async function carte(d) {
  const fichier = await lire(`/repos/${COMPTE}/${d.name}/contents/.github/profil.json`, true);
  const fiche = fichier && JSON.parse(Buffer.from(fichier.content, 'base64').toString('utf8'));
  if (fiche?.afficher === false) return null;
  if (fiche) verifier(d.name, fiche);
  const { titre = d.name, description = d.description ?? '', alt = titre, liens = [] } = fiche ?? {};
  let etat = fiche?.etat ?? '';
  if (etat.includes('{version}')) {
    const derniere = await lire(`/repos/${COMPTE}/${d.name}/releases/latest`, true);
    if (!derniere) throw new Error(`${d.name} : « {version} » demandé, mais aucune version publiée`);
    etat = etat.replaceAll('{version}', derniere.tag_name.replace(/^v/, ''));
  }
  const image = `images/carte-${d.name}.svg`, page = liens[0]?.url ?? d.html_url;
  const bas = [etat && `<b>${propre(etat)}</b>`, ...liens.map(l => `<a href="${propre(l.url)}">${propre(l.texte)}</a>`), `<a href="${d.html_url}">Code public</a>`];
  return ['    <td width="50%" valign="top">',
    existsSync(image) && `      <a href="${propre(page)}"><img src="${image}" width="100%" alt="${propre(alt)}"></a>`,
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

const cartes = [];
for (const d of publics) { const c = await carte(d); if (c) cartes.push(c); }
if (!cartes.length) throw new Error('Aucun projet public trouvé : page laissée telle quelle');

const lignes = [];
for (let i = 0; i < cartes.length; i += 2) lignes.push(`  <tr>\n${cartes.slice(i, i + 2).join('\n')}\n  </tr>`);
const readme = readFileSync('README.md', 'utf8'), a = readme.indexOf(DEBUT), b = readme.indexOf(FIN);
if (a < 0 || b < a) throw new Error('Repères « projets-publics » introuvables dans README.md');
const nouveau = `${readme.slice(0, a)}${DEBUT}\n<table>\n${lignes.join('\n')}\n</table>\n${readme.slice(b)}`;
if (nouveau === readme) console.log('Déjà à jour');
else { writeFileSync('README.md', nouveau); console.log(`README.md mis à jour : ${cartes.length} projets publics`); }
