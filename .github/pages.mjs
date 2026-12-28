// Dresse la liste des pages publiques de Timo, lue par le site et par liens.js.
// Deux sources : les dépôts publics qui ont une page, et docs/pages-en-plus.json, rempli à la main
// pour une page publique dont le dépôt est privé. Une page qui ne répond pas est laissée de côté.
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs';

const compte = process.env.GITHUB_REPOSITORY_OWNER, SECTIONS = ['tipe', 'atpa', 'ear', 'studybet', 'memoire', 'volley'];
// Sinon, il suffit de donner au dépôt un sujet (topic) du nom de la section : « atpa », « tipe »…
const CONNUS = { 'ear-formations-cc': ['ear', 'Formations du recensement'], 'memoire-ia': ['memoire', 'Mémoire IA'] };

const depots = [];
for (let page = 1; ; page++) {
  // Cette adresse ne renvoie que les dépôts publics, quel que soit le jeton.
  const r = await fetch(`https://api.github.com/users/${compte}/repos?per_page=100&page=${page}`, { headers: { authorization: `Bearer ${process.env.JETON}` } });
  if (!r.ok) throw new Error(`GitHub répond ${r.status}`);
  const lot = await r.json(); depots.push(...lot); if (lot.length < 100) break;
}
const trouvees = depots.filter(d => d.private === false && !d.fork && !d.archived && d.name !== compte && (d.homepage || d.has_pages))
  .map(d => ({ titre: CONNUS[d.name]?.[1] ?? (d.description || d.name), url: d.homepage || `https://${compte}.github.io/${d.name}/`, projet: SECTIONS.find(s => d.topics?.includes(s)) ?? CONNUS[d.name]?.[0] ?? null }));
const ajoutees = JSON.parse(readFileSync('docs/pages-en-plus.json', 'utf8')).map(({ titre, url, projet = null }) => ({ titre, url, projet }));

const pages = [];
for (const p of [...ajoutees, ...trouvees]) {
  if (!/^https:\/\//.test(p.url) || pages.some(q => q.url === p.url)) continue;
  const r = await fetch(p.url, { signal: AbortSignal.timeout(20000) }).catch(() => null);
  if (r?.ok) pages.push(p); else console.log(`Laissée de côté, ne répond pas : ${p.url}`);
}
mkdirSync('sortie', { recursive: true });
writeFileSync('sortie/pages.json', JSON.stringify(pages, null, 2) + '\n'); console.log(pages);
