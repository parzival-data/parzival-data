"""Dessine le serpent qui parcourt les contributions GitHub de l'année.

Le serpent s'allonge et s'épaissit à chaque vraie contribution mangée, jamais avec les « pommes »,
qui sont décoratives (logos des projets et de quelques outils, posés sur des jours sans activité).
Pendant le parcours, il reste dans les cases et ne se traverse pas. À partir de SEUIL contributions
dans l'année, il finit par sortir de la grille : plus il y en a, plus il est énorme et plus il casse.
Usage : JETON=... python3 .github/serpent.py <compte> <dossier>
"""
import datetime, json, math, os, pathlib, random, re, sys, urllib.request
from collections import deque

PAS, COTE, MARGE = 16, 12, 20
LONGUEUR = 5  # au départ, en cases
SEUIL, ENORME = 300, 4000  # contributions par an : début des dégâts, dégâts maximaux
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
    """Renvoie {(semaine, jour): (niveau de 0 à 4, nombre de contributions)}."""
    question = """query($c:String!){user(login:$c){contributionsCollection{contributionCalendar{
      weeks{contributionDays{weekday contributionLevel contributionCount}}}}}}"""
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
    return {(x, j["weekday"]): (NIVEAUX.index(j["contributionLevel"]), j["contributionCount"])
            for x, s in enumerate(semaines) for j in s["contributionDays"]}


def taille(contributions):
    """Longueur en cases et épaisseur en pixels : chaque contribution compte, de moins en moins."""
    part = 1 - math.exp(-contributions / 700)
    return LONGUEUR + 45 * part, 8 + 5 * part


def grandir(longueur, contributions):
    """La queue attend pendant que le corps s'allonge : pas plus d'une case par pas."""
    return min(taille(contributions)[0], longueur + 1)


def voisines(grille, case):
    x, y = case
    return [c for c in ((x + 1, y), (x, y + 1), (x, y - 1), (x - 1, y)) if c in grille]


def chemin(grille, trace, longueur, buts, voulue=0):
    """Plus court chemin de la tête à un but, en tenant compte des cases que la queue libère.

    Tant que le serpent n'a pas atteint la longueur voulue, sa queue ne bouge pas."""
    n, attente = math.ceil(longueur), max(0, math.ceil(voulue - longueur))
    libre_dans = {c: i + 1 + attente for i, c in enumerate(trace[-n:])}
    file, avant = deque([(trace[-1], 0)]), {trace[-1]: None}
    while file:
        case, pas = file.popleft()
        if case in buts and pas:
            route = []
            while avant[case]:
                route.append(case)
                case = avant[case]
            return route[::-1]
        for c in voisines(grille, case):
            if c not in avant and libre_dans.get(c, 0) <= pas + 1:
                avant[c] = case
                file.append((c, pas + 1))
    return None


def issue(grille, trace, longueur, voulue):
    """Vrai si la tête peut encore rejoindre la queue : le serpent n'est pas enfermé."""
    return chemin(grille, trace, longueur, {trace[-math.ceil(longueur)]}, voulue) is not None


def parcourir(grille, comptes, pommes):
    """Renvoie la trace, l'instant où chaque case est mangée, le cumul et la longueur à chaque pas, et les croisements."""
    # Une semaine entamée peut n'avoir qu'un jour : cette case en cul-de-sac se mange en premier ou en dernier.
    impasses = {c for c in grille if len(voisines(grille, c)) == 1}
    debut = min(grille)
    trace = [(debut[0] + i, debut[1]) for i in range(LONGUEUR)]
    reste = {c for c, n in comptes.items() if n} | set(pommes)
    total, mange, cumul, croisements, errance = 0, {}, [], 0, 0
    longueurs = [LONGUEUR]
    for c in trace:
        if c in reste:
            reste.discard(c)
            mange[c] = 0
            total += comptes.get(c, 0)
    cumul.append(total)

    def avancer(case):
        nonlocal total
        trace.append(case)
        if case in reste:
            reste.discard(case)
            mange[case] = len(trace) - LONGUEUR
            total += comptes.get(case, 0)
        cumul.append(total)
        longueurs.append(grandir(longueurs[-1], total))

    while reste:
        longueur, voulue = longueurs[-1], taille(total)[0]
        candidats, choix = set(reste - impasses or reste), None
        for _ in range(12):  # les buts les plus proches d'abord, sans jamais s'enfermer
            route = chemin(grille, trace, longueur, candidats, voulue) if candidats else None
            if route is None:
                break
            arrivee, apres = longueur, taille(total + comptes.get(route[-1], 0))[0]
            for case in route:
                arrivee = min(apres if case == route[-1] else voulue, arrivee + 1)
            if len(reste) == 1 or issue(grille, trace + route, arrivee, apres):
                choix = route
                break
            candidats.discard(route[-1])
        if choix and errance < 400:
            errance = 0
            for case in choix:
                avancer(case)
            continue
        # Aucun but sûr : suivre la queue pour gagner de la place.
        errance += 1
        corps = set(trace[-math.ceil(longueur) + 1:])
        pas = [c for c in voisines(grille, trace[-1]) if c not in corps]
        surs = [c for c in pas if issue(grille, trace + [c], min(voulue, longueur + 1), voulue)]
        if (surs or pas) and errance < 400:
            fin = trace[-math.ceil(longueur)]
            avancer(max(surs or pas, key=lambda c: abs(c[0] - fin[0]) + abs(c[1] - fin[1])))
        else:  # dernier recours, pour ne jamais rester bloqué
            croisements += 1
            errance = 0
            for case in chemin(grille, trace[-1:], 1, reste):
                avancer(case)
    return trace, mange, cumul, longueurs, croisements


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


def centre(case):
    return case[0] * PAS + COTE / 2, case[1] * PAS + COTE / 2


def sortie(depart, largeur, hauteur, epaisseur):
    """Grande sinusoïde par laquelle le serpent traverse toute l'image, puis en sort."""
    x0, y0 = depart
    sens = -1 if x0 > largeur / 2 else 1
    bout = largeur + 60 + epaisseur if sens > 0 else -60 - epaisseur
    milieu, ampleur = hauteur / 2, hauteur / 2 - 4
    # Un petit demi-tour vers le bord le plus proche, puis la traversée.
    bord = largeur - 14 if sens < 0 else 14
    points, n = [], 60
    for i in range(1, 25):
        a = i / 24
        points.append((x0 + (bord - x0) * a, y0 + (milieu - y0) * a + math.sin(a * math.pi) * 12))
    for i in range(1, n * 4 + 1):
        a = i / (n * 4)
        points.append((bord + (bout - bord) * a, milieu + math.sin(a * math.pi * 7) * ampleur * min(1, a * 6)))
    return points


def fissure(hasard, x, y, angle, longueur):
    points = [(x, y)]
    for _ in range(max(3, int(longueur / 9))):
        a = angle + hasard.uniform(-.8, .8)
        x, y = x + math.cos(a) * 9, y + math.sin(a) * 9
        points.append((x, y))
    return "M" + "L".join(f"{x:.0f} {y:.0f}" for x, y in points)


def dessiner(grille, niveaux, pommes, trace, mange, cumul, longueurs, couleurs, graine):
    hasard = random.Random(graine)
    contributions = cumul[-1]
    force = max(0, min(1, (contributions - SEUIL) / (ENORME - SEUIL)))
    force = math.sqrt(force)
    largeur, hauteur = (max(x for x, _ in grille) + 1) * PAS - 4, 7 * PAS - 4
    # Tracé complet, en pixels, avec la distance et l'instant de chaque point.
    points = [centre(c) for c in trace]
    marche = len(cumul) - 1
    instants = [i - LONGUEUR + 1 for i in range(len(trace))]
    longueur, epaisseur = longueurs[-1], taille(contributions)[1]
    geante = epaisseur + 62 * force
    if force:
        distance = 0
        for p in sortie(points[-1], largeur, hauteur, geante):
            distance += math.dist(points[-1], p)
            points.append(p)
            instants.append(marche + distance / 34)  # il accélère
    parcouru = [0]
    for p, q in zip(points, points[1:]):
        parcouru.append(parcouru[-1] + math.dist(p, q))
    fin = instants[-1] + (longueur * PAS / 34 if force else 4)
    total = fin + 12
    pc = lambda n: f"{max(0, min(100, 100 * n / total)):.2f}%"
    duree = f"{total * DUREE_PAS:.1f}s"
    css = [f"#v *{{animation:{duree} linear infinite}}#v .n{{animation:none}}",
           ".m{transform-box:fill-box;transform-origin:center}",
           "#v .g{animation-name:g}@keyframes g{0%{opacity:0}1%," + pc(fin + 2) + "{opacity:1}" + pc(fin + 5) + ",100%{opacity:0}}"]
    repousse = pc(total - 4)

    # Corps : un seul tracé, dont on ne montre que la portion occupée par le serpent.
    cles = []
    for i in range(marche + 1):
        l, e = longueurs[i], taille(cumul[i])[1]
        if i in (0, marche) or cumul[i] != cumul[i - 1] or cumul[i + 1] != cumul[i] or longueurs[i] - longueurs[i - 1] != longueurs[i + 1] - l:
            cles.append((i, parcouru[i + LONGUEUR - 1], (l - 1) * PAS, e))
    if force:
        for i in range(marche + LONGUEUR, len(points), 6):
            a = min(1, (instants[i] - marche) / 6)
            cles.append((instants[i], parcouru[i], (longueur - 1) * PAS * (1 + .8 * force * a), epaisseur + (geante - epaisseur) * a))
        cles.append((instants[-1], parcouru[-1], (longueur - 1) * PAS * (1 + .8 * force), geante))
        cles.append((fin, parcouru[-1], .1, geante))
    vide = math.ceil(parcouru[-1] + 2000)
    for nom, part, plus in (("b", 1, 2.5), ("c", 1, 0), ("d", .28, 0)):  # contour, corps, dos
        css.append(f"#v .{nom}{{animation-name:{nom}}}@keyframes {nom}{{" + "".join(
            f"{pc(t)}{{stroke-dasharray:{l:.0f} {vide};stroke-dashoffset:{l - d:.0f};stroke-width:{e * part + plus:.1f}}}" for t, d, l, e in cles)
            + f"100%{{stroke-dasharray:{cles[-1][2]:.0f} {vide};stroke-dashoffset:{cles[-1][2] - cles[-1][1]:.0f};stroke-width:{cles[-1][3] * part + plus:.1f}}}}}")
    virages = [0] + [i for i in range(1, len(trace) - 1) if points[i][0] - points[i - 1][0] != points[i + 1][0] - points[i][0]
                     or points[i][1] - points[i - 1][1] != points[i + 1][1] - points[i][1]] + [len(trace) - 1]
    trait = "M" + "L".join(f"{points[i][0]:.0f} {points[i][1]:.0f}" for i in virages + list(range(len(trace), len(points))))
    d0, l0, e0 = cles[0][1:]
    initial = f'stroke-dasharray="{l0:.0f} {vide}" stroke-dashoffset="{l0 - d0:.0f}"'

    # Tête : elle suit le même tracé et regarde devant elle.
    tete, angle = [], 0
    utiles = {i - LONGUEUR + 1 for i in virages} | {t for t, *_ in cles if t <= marche} | {0, marche}
    for i in range(LONGUEUR - 1, len(points)):
        t = instants[i]
        if t <= marche and t not in utiles or t > marche and (i - len(trace)) % 4 and i < len(points) - 1:
            continue
        # Direction du pas suivant ; en grand, la tête grossit avec le corps.
        p, q = (points[i], points[i + 1]) if i + 1 < len(points) else (points[i - 1], points[i])
        vise = math.degrees(math.atan2(q[1] - p[1], q[0] - p[0]))
        vise = angle + (vise - angle + 180) % 360 - 180
        e = taille(cumul[t])[1] if t <= marche else epaisseur + (geante - epaisseur) * min(1, (t - marche) / 6)
        forme = lambda a: f"{{transform:translate({points[i][0]:.0f}px,{points[i][1]:.0f}px) rotate({a:.0f}deg) scale({e / 12:.2f})}}"
        if t <= marche and t > 0 and vise != angle:
            tete.append(pc(t - .25) + f"{{transform:translate({points[i][0] - (points[i][0] - points[i - 1][0]) / 4:.0f}px,{points[i][1] - (points[i][1] - points[i - 1][1]) / 4:.0f}px) rotate({angle:.0f}deg) scale({e / 12:.2f})}}")
        angle = vise
        tete.append(pc(t) + forme(angle))
    derniere = tete[-1][tete[-1].index("{"):]
    premiere = tete[0][tete[0].index("{") + 1:-1]
    css.append("#v .t{animation-name:t}@keyframes t{" + "".join(tete) + "100%" + derniere + "}")

    # Cases : les mangées disparaissent ; celles que le géant percute volent en éclats.
    chocs = {}
    for i in range(len(trace), len(points)):
        for case in grille:
            if case not in chocs and math.dist(points[i], centre(case)) < geante * .55:
                chocs[case] = (instants[i], points[i])
    fond, dessus = [], []
    for i, case in enumerate(sorted(grille)):
        x, y = pose(case)
        rect = f'<rect x="{x}" y="{y}" width="{COTE}" height="{COTE}" rx="3" fill="{{}}" class="{{}}"/>'
        if case in chocs and hasard.random() < .25 + .75 * force:
            t, (px, py) = chocs[case]
            cx, cy = centre(case)
            a = math.atan2(cy - py, cx - px) + hasard.uniform(-.5, .5)
            v = hasard.uniform(20, 45) * (.6 + force)
            css.append(f"#v .e{i}{{animation-name:e{i}}}@keyframes e{i}{{0%,{pc(t)}{{transform:none;opacity:1}}{pc(t + 6)}{{transform:translate({math.cos(a) * v:.0f}px,{math.sin(a) * v + 12:.0f}px) rotate({hasard.randint(-300, 300)}deg);opacity:.9}}"
                       f"{pc(t + 14)}{{transform:translate({math.cos(a) * v * 1.3:.0f}px,{hauteur + 40 - y}px) rotate({hasard.randint(-500, 500)}deg);opacity:0}}{repousse}{{transform:none;opacity:0}}100%{{transform:none;opacity:1}}}}")
            fond.append(rect.format(couleurs[0], f"m e{i}"))
        else:
            fond.append(rect.format(couleurs[0], "n"))
        if niveaux[case]:
            t = mange.get(case, total)
            css.append(f"#v .m{i}{{animation-name:m{i}}}@keyframes m{i}{{0%,{pc(t)}{{opacity:1}}{pc(t + .3)},{repousse}{{opacity:0}}100%{{opacity:1}}}}")
            fond.append(rect.format(couleurs[niveaux[case]], f"m{i}"))
    for i, (case, nom) in enumerate(pommes.items()):
        x, y = pose(case)
        t = mange.get(case, total)
        css.append(f"#v .p{i}{{animation-name:p{i}}}@keyframes p{i}{{0%,{pc(t)}{{opacity:1}}{pc(t + .3)},{repousse}{{opacity:0}}100%{{opacity:1}}}}")
        dessus.append(f'<g class="p{i}"><g class="n" transform="translate({x} {y})">{logo(nom, f"l{i}-")}</g></g>'.replace("<g class=\"n\"", '<g class="n"'))

    # Cadre et fissures.
    m = MARGE - 7
    cadre = f'<rect class="n" x="{-m}" y="{-m}" width="{largeur + 2 * m}" height="{hauteur + 2 * m}" rx="10" fill="none" stroke="{couleurs[1]}" stroke-width="1.5"/>'
    fissures = []
    if force:
        passage = [(instants[i], points[i]) for i in range(len(trace), len(points)) if 0 < points[i][0] < largeur]
        nombre = 2 + round(16 * force)
        for i in range(nombre):
            t, (px, _) = passage[(2 * i + 1) * len(passage) // (2 * nombre)]
            haut = hasard.random() < .5
            d = fissure(hasard, px + hasard.uniform(-20, 20), -m if haut else hauteur + m, math.pi / 2 if haut else -math.pi / 2, 30 + 80 * force)
            css.append(f"#v .f{i}{{animation-name:f{i}}}@keyframes f{i}{{0%,{pc(t)}{{stroke-dashoffset:200;opacity:1}}{pc(t + 2)},{pc(fin + 5)}{{stroke-dashoffset:0;opacity:1}}{repousse},100%{{stroke-dashoffset:0;opacity:0}}}}")
            fissures.append(f'<path class="f{i}" d="{d}" stroke-dasharray="200" stroke-dashoffset="200"/>')
        # L'image tremble et penche au passage du géant.
        secousses = [f"0%,{pc(marche)}{{transform:none}}"]
        duree_choc = instants[-1] - marche
        for k in range(1, 24):
            s = (1 if k % 2 else -1) * force
            secousses.append(f"{pc(marche + duree_choc * k / 24)}{{transform:translate({s * 2.2:.1f}px,{-s * 1.8:.1f}px) rotate({s * .35 + force * 1.2 * k / 24:.2f}deg)}}")
        secousses.append(f"{pc(fin + 5)}{{transform:rotate({force * 1.2:.2f}deg)}}{repousse},100%{{transform:none}}")
        css.append("#v .q{transform-origin:50% 50%;animation-name:q}@keyframes q{" + "".join(secousses) + "}")
    css.append("@media (prefers-reduced-motion:reduce){#v *{animation:none!important}}")
    traits = 'fill="none" stroke-linecap="round" stroke-linejoin="round"'
    return (f'<svg id="v" xmlns="http://www.w3.org/2000/svg" viewBox="{-MARGE} {-MARGE} {largeur + 2 * MARGE} {hauteur + 2 * MARGE}" width="{largeur + 2 * MARGE}" height="{hauteur + 2 * MARGE}">'
            f'<desc class="n">{contributions} contributions sur un an</desc><style class="n">{"".join(css)}</style>'
            f'<g class="q">{cadre}{"".join(fond)}{"".join(dessus)}<g class="n" {traits} stroke="{couleurs[4]}" stroke-width="1.6">{"".join(fissures)}</g></g>'
            f'<g class="g"><path class="b" d="{trait}" {traits} stroke="#b8431a" stroke-width="{e0 + 2.5:.1f}" {initial}/>'
            f'<path class="c" d="{trait}" {traits} stroke="#ff874d" stroke-width="{e0:.1f}" {initial}/>'
            f'<path class="d" d="{trait}" {traits} stroke="#ffb185" stroke-width="{e0 * .28:.1f}" {initial}/>'
            f'<g class="t" style="{premiere}"><circle class="n" r="6" fill="#ff874d"/><circle class="n" cx="2" cy="-2.6" r="1.5" fill="#1c1338"/><circle class="n" cx="2" cy="2.6" r="1.5" fill="#1c1338"/></g></g></svg>\n')


def fabriquer(jours, dossier, graine):
    hasard = random.Random(graine)
    grille = set(jours)
    niveaux = {c: n for c, (n, _) in jours.items()}
    comptes = {c: k for c, (n, k) in jours.items()}
    vides = sorted(c for c in grille if not comptes[c] and len(voisines(grille, c)) > 1)
    noms = (PROJETS + hasard.sample(OUTILS, NB_OUTILS))[:len(vides)]
    # Une pomme par tranche de l'année, pour qu'elles soient bien réparties.
    pommes = {hasard.choice(vides[i * len(vides) // len(noms):(i + 1) * len(vides) // len(noms)]): nom
              for i, nom in enumerate(hasard.sample(noms, len(noms)))}
    trace, mange, cumul, longueurs, croisements = parcourir(grille, comptes, pommes)
    os.makedirs(dossier, exist_ok=True)
    for nom, couleurs in THEMES.items():
        with open(f"{dossier}/serpent-{nom}.svg", "w", encoding="utf-8") as f:
            f.write(dessiner(grille, niveaux, pommes, trace, mange, cumul, longueurs, couleurs, graine))
    return trace, mange, cumul, longueurs, croisements, pommes


if __name__ == "__main__":
    compte, dossier = sys.argv[1:3]
    fabriquer(lire(compte, os.environ["JETON"]), dossier, datetime.date.today().isoformat())
