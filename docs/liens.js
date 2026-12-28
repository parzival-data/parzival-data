// Relie une page publique de Timo aux autres. À placer là où les liens doivent s'afficher :
// <script src="https://parzival-data.github.io/parzival-data/liens.js" async></script>
(() => {
  const ici = document.currentScript, SITE = 'https://parzival-data.github.io/parzival-data/', nav = document.createElement('nav'); nav.setAttribute('aria-label', 'Autres pages de Timo Nogier');
  const ombre = nav.attachShadow({ mode: 'open' }), style = document.createElement('style');
  style.textContent = 'p{margin:0;padding:12px 16px;display:flex;flex-wrap:wrap;gap:6px 18px;font:inherit}a{color:inherit;text-underline-offset:3px}a:first-child{font-weight:700}';
  const ligne = document.createElement('p'), lien = (texte, url) => { const a = document.createElement('a'); a.href = url; a.textContent = texte; ligne.append(a); };
  lien('Timo Nogier', SITE); ombre.append(style, ligne); ici ? ici.after(nav) : document.body.append(nav);
  fetch('https://raw.githubusercontent.com/parzival-data/parzival-data/pages/pages.json').then(r => r.ok ? r.json() : []).then(l => { for (const p of l) if (/^https:\/\//.test(p.url) && !location.href.startsWith(p.url)) lien(p.titre, p.url); }).catch(() => {});
})();
