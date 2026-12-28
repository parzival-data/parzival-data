"""Dessine le serpent qui parcourt les contributions GitHub de l'année.

Le serpent ne quitte jamais la grille et ne se traverse pas. Les cases violettes sont les vraies
contributions. Les « pommes » sont décoratives : ce sont les logos des projets et de quelques outils,
posés sur des jours sans activité.
Usage : JETON=... python3 .github/serpent.py <compte> <dossier>
"""
import datetime, functools, json, os, pathlib, random, re, sys, urllib.request
from collections import deque

PAS, COTE, LONGUEUR = 16, 12, 5
IMAGES = pathlib.Path(__file__).resolve().parent.parent / "images"
PROJETS = ["logos/memoire", "logos/studybet", "logos/volley", "logos/tipe"]
OUTILS = ["python", "r", "ocaml", "latex", "ortools", "rust", "typescript", "react", "claudecode", "codex", "mistral", "qwen", "onyxia"]
NB_OUTILS = 5  # tirés au sort chaque jour
DUREE_PAS = 0.09  # secondes par case
THEMES = {
    "clair": ["#ebe6fb", "#cbb9f5", "#a487ea", "#6f4fd0", "#2a1a6e"],
    "sombre": ["#221a45", "#4a3a9a", "#6f5ad0", "#9d89ee", "#d9ccff"],
}
NIVEAUX = ["NONE", "FIRST_QUARTILE", "SECOND_QUARTILE", "THIRD_QUARTILE", "FOURTH_QUARTILE"]


def lire(compte, jeton):
    """Renvoie {(semaine, jour): niveau de 0 à 4}."""
    question = """query($c:String!){user(login:$c){contributionsCollection{contributionCalendar{
      weeks{contributionDays{weekday contributionLevel}}}}}}"""
    requete = urllib.request.Request(
        "https://api.github.com/graphql",
        json.dumps({"query": question, "variables": {"c": compte}}).encode(),
        {"Authorization": f"Bearer {jeton}", "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(requete, timeout=30) as reponse:
        donnees = json.load(reponse)
    if donnees.get("errors"):
        raise SystemExit(f"GitHub a refusé la demande : {donnees['errors']}")
    semaines = donnees["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
    return {(x, j["weekday"]): NIVEAUX.index(j["contributionLevel"])
            for x, s in enumerate(semaines) for j in s["contributionDays"]}


def suites(grille, corps):
    x, y = corps[0]
    # La queue avance en même temps que la tête : sa case se libère.
    return [c for c in ((x + 1, y), (x, y + 1), (x, y - 1), (x - 1, y)) if c in grille and c not in corps[:-1]]


def chemin(grille, corps, buts, dernier=False):
    """Plus court chemin de la tête à un but, sans sortir ni se toucher.

    Le serpent ne s'arrête jamais dans une impasse, sauf pour sa toute dernière case."""
    @functools.lru_cache(None)
    def libre(corps, n=LONGUEUR):
        return n == 0 or any(libre((c,) + corps[:-1], n - 1) for c in suites(grille, corps))

    file, avant = deque([corps]), {corps: None}
    while file:
        etat = file.popleft()
        if etat[0] in buts and etat != corps:
            route = []
            while avant[etat]:
                route.append(etat[0])
                etat = avant[etat]
            return route[::-1]
        for c in suites(grille, etat):
            suivant = (c,) + etat[:-1]
            if suivant not in avant and (libre(suivant) or dernier and c in buts):
                avant[suivant] = etat
                file.append(suivant)
    return None


def parcourir(grille, pommes):
    debut = min(x for x, y in grille if all((x, j) in grille for j in range(7)))
    trace = [(debut + i, 0) for i in range(LONGUEUR)]  # le serpent démarre déjà dans les cases
    reste = {c for c, n in grille.items() if n} | set(pommes)
    mange = {c: 0 for c in trace if c in reste}
    reste -= set(trace)
    while reste:
        route = chemin(grille, tuple(trace[::-1][:LONGUEUR]), reste)
        if route is None:
            route = chemin(grille, tuple(trace[::-1][:LONGUEUR]), reste, dernier=True)
        if route is None:
            break
        for case in route:
            trace.append(case)
            if case in reste:
                reste.discard(case)
                mange[case] = len(trace) - LONGUEUR
    return trace, mange


def logo(nom, prefixe):
    """Logo prêt à être posé dans une case, avec des identifiants propres à lui."""
    s = (IMAGES / f"{nom if '/' in nom else 'outils/' + nom}.svg").read_text(encoding="utf-8")
    debut = s.index("<svg")
    fin = s.index(">", debut)
    balise, corps = s[debut:fin], s[fin + 1:s.rindex("</svg>")]
    boite = re.search(r'viewBox="([^"]+)"', balise)
    boite = boite.group(1) if boite else "0 0 {} {}".format(*re.search(r'width="(\d+)" height="(\d+)"', balise).groups())
    remplissage = re.search(r'\sfill="[^"]*"', balise)
    corps = re.sub(r"<title>.*?</title>|<!--.*?-->", "", corps, flags=re.S)
    corps = re.sub(r'\bid="([^"]+)"', rf'id="{prefixe}\1"', corps)
    corps = re.sub(r"url\(#([^)]+)\)", rf"url(#{prefixe}\1)", corps)
    corps = re.sub(r'href="#([^"]+)"', rf'href="#{prefixe}\1"', corps)
    return (f'<svg x="-2" y="-2" width="16" height="16" viewBox="{boite}"'
            f'{remplissage.group(0) if remplissage else ""}>{corps}</svg>')


def pose(case):
    return case[0] * PAS, case[1] * PAS


def dessiner(grille, pommes, trace, mange, couleurs):
    pas = len(trace) - LONGUEUR
    total = pas + 14  # une courte pause, puis tout repousse
    pc = lambda n: f"{100 * n / total:.2f}%"
    duree = f"{total * DUREE_PAS:.1f}s"
    largeur, hauteur = (max(x for x, _ in grille) + 1) * PAS + 12, 7 * PAS + 12
    css = [f".s,.m,.g{{animation:{duree} linear infinite}}",
           ".g{animation-name:g}@keyframes g{0%{opacity:0}1%," + pc(pas + 5) + "{opacity:1}" + pc(pas + 9) + ",100%{opacity:0}}"]
    fond, pommes_svg, serpent = [], [], []
    for i, (case, niveau) in enumerate(sorted(grille.items())):
        x, y = pose(case)
        rect = f'<rect x="{x}" y="{y}" width="{COTE}" height="{COTE}" rx="3" fill="{{}}"{{}}/>'
        fond.append(rect.format(couleurs[0], ""))
        if niveau:
            css.append(f"@keyframes m{i}{{0%,{pc(mange.get(case, total))}{{opacity:1}}{pc(mange.get(case, total) + .3)},{pc(pas + 9)}{{opacity:0}}100%{{opacity:1}}}}")
            fond.append(rect.format(couleurs[niveau], f' class="m" style="animation-name:m{i}"'))
    for i, (case, nom) in enumerate(pommes.items()):
        x, y = pose(case)
        t = mange.get(case, total)
        css.append(f"@keyframes p{i}{{0%,{pc(t)}{{opacity:1}}{pc(t + .3)},{pc(pas + 9)}{{opacity:0}}100%{{opacity:1}}}}")
        pommes_svg.append(f'<g class="m" style="animation-name:p{i}" transform="translate({x} {y})">{logo(nom, f"l{i}-")}</g>')
    for i in range(LONGUEUR - 1, -1, -1):
        points = [pose(trace[LONGUEUR - 1 - i + n]) for n in range(pas + 1)]
        # On ne garde que les départs, les virages et l'arrivée.
        cles = [n for n in range(pas + 1) if n in (0, pas) or
                (points[n][0] - points[n - 1][0], points[n][1] - points[n - 1][1]) !=
                (points[n + 1][0] - points[n][0], points[n + 1][1] - points[n][1])]
        css.append(f"@keyframes s{i}{{" + "".join(f"{pc(n)}{{transform:translate({points[n][0]}px,{points[n][1]}px)}}" for n in cles)
                   + f"100%{{transform:translate({points[-1][0]}px,{points[-1][1]}px)}}}}")
        t = COTE - i * 1.2
        b = (COTE - t) / 2
        yeux = '<circle cx="4" cy="4.2" r="1.3" fill="#1c1338"/><circle cx="8" cy="4.2" r="1.3" fill="#1c1338"/>' if i == 0 else ""
        serpent.append(f'<g class="s" style="animation-name:s{i};transform:translate({points[0][0]}px,{points[0][1]}px)">'
                       f'<rect x="{b:.1f}" y="{b:.1f}" width="{t:.1f}" height="{t:.1f}" rx="3.5" fill="#ff874d"/>{yeux}</g>')
    css.append("@media (prefers-reduced-motion:reduce){*{animation:none!important}}")
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="-8 -8 {largeur} {hauteur}" width="{largeur}" height="{hauteur}">'
            f'<style>{"".join(css)}</style>{"".join(fond)}{"".join(pommes_svg)}<g class="g">{"".join(serpent)}</g></svg>\n')


def fabriquer(grille, dossier, graine):
    hasard = random.Random(graine)
    vides = sorted(c for c, n in grille.items() if n == 0 and c[1] > 0)
    noms = PROJETS + hasard.sample(OUTILS, NB_OUTILS)
    noms = noms[:len(vides)]
    # Une pomme par tranche de l'année, pour qu'elles soient bien réparties.
    pommes = {hasard.choice(vides[i * len(vides) // len(noms):(i + 1) * len(vides) // len(noms)]): nom
              for i, nom in enumerate(hasard.sample(noms, len(noms)))}
    trace, mange = parcourir(grille, pommes)
    os.makedirs(dossier, exist_ok=True)
    for nom, couleurs in THEMES.items():
        with open(f"{dossier}/serpent-{nom}.svg", "w", encoding="utf-8") as f:
            f.write(dessiner(grille, pommes, trace, mange, couleurs))
    return trace, mange, pommes


if __name__ == "__main__":
    compte, dossier = sys.argv[1:3]
    fabriquer(lire(compte, os.environ["JETON"]), dossier, datetime.date.today().isoformat())
