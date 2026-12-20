"""Turns a GitHub contribution calendar into an ASCII fireworks show (SVG).
Each week of the graph launches a rocket from its column; bigger weeks, bigger bursts.
Usage: GITHUB_TOKEN=... python fireworks.py <user> <out.svg>   (FAKE=1 for random data)"""
import json, math, os, random, sys, urllib.request

def fetch(user):
    if os.environ.get("FAKE"):
        random.seed(5)
        return [[max(0, int(random.gauss(2, 3))) if random.random() < .55 else 0 for _ in range(7)] for _ in range(53)]
    q = {"query": "query($u:String!){user(login:$u){contributionsCollection{contributionCalendar{weeks{contributionDays{contributionCount}}}}}}",
         "variables": {"u": user}}
    req = urllib.request.Request("https://api.github.com/graphql", json.dumps(q).encode(),
                                 {"Authorization": "bearer " + os.environ["GITHUB_TOKEN"], "Content-Type": "application/json"})
    weeks = json.load(urllib.request.urlopen(req))["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
    return [[d["contributionCount"] for d in w["contributionDays"]] for w in weeks]

def build(weeks):
    random.seed(42)
    W, H, CELL, GAP = 1000, 420, 11, 3
    gx0 = (W - len(weeks) * (CELL + GAP)) // 2
    gy0 = H - 7 * (CELL + GAP) - 18
    STEP, BURST = 0.42, 3.6                                # seconds between launches, one firework's life
    active = [i for i, w in enumerate(weeks) if sum(w)]
    L = round(max(len(active), 1) * STEP + BURST + 1.5, 2)  # loop length
    pct = lambda s: f"{100 * s / L:.2f}%"
    rise, boom = 0.9, 0.9 + 0.12                           # rocket flight, burst start (s)
    mx = max(max(sum(w) for w in weeks), 1)
    pal = ["#00f0ff", "#ff2bd6", "#a855f7", "#facc15", "#3ef0a0", "#7dd3fc", "#ff9ed8", "#fff4d6"]
    lvl = ["#161b22", "#2b1d4f", "#5b21b6", "#a21caf", "#ff2bd6"]
    css = f"""text{{font-family:ui-monospace,Menlo,Consolas,monospace;text-anchor:middle;dominant-baseline:central}}
.p,.r,.f,.k{{animation-duration:{L}s;animation-iteration-count:infinite;animation-delay:var(--d);opacity:0}}
.p{{animation-name:p;animation-timing-function:cubic-bezier(.12,.75,.25,1)}}.r{{animation-name:r;animation-timing-function:ease-out}}
.f{{animation-name:f}}.k{{animation-name:k;opacity:1}}.s{{animation:s 3s ease-in-out infinite}}
.z1{{font-size:13px}}.z2{{font-size:11px}}.z3{{font-size:9px}}.z4{{font-size:7px}}
@keyframes r{{0%{{transform:translate(0,var(--h));opacity:1}}{pct(rise)}{{transform:translate(0,0);opacity:1}}{pct(boom)},100%{{transform:translate(0,0);opacity:0}}}}
@keyframes p{{0%,{pct(rise)}{{transform:translate(0,0) rotate(calc(var(--a)*1deg)) scale(.3);opacity:0}}{pct(boom)}{{opacity:1}}{pct(boom+1.1)}{{transform:translate(calc(var(--x)*1px),calc(var(--y)*1px)) rotate(calc(var(--a)*1deg));opacity:1}}{pct(BURST)}{{transform:translate(calc(var(--x)*1.1px),calc(var(--y)*1.1px + 30px)) rotate(calc(var(--a)*1deg)) scale(.7);opacity:0}}100%{{opacity:0}}}}
@keyframes f{{0%,{pct(rise)}{{opacity:0}}{pct(boom)}{{opacity:.55}}{pct(boom+.5)},100%{{opacity:0}}}}
@keyframes k{{0%{{fill:#fff}}{pct(.5)}{{fill:var(--c)}}100%{{fill:var(--c)}}}}
@keyframes s{{0%,100%{{opacity:.15}}50%{{opacity:.85}}}}"""
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}"><style>{css}</style>',
         '<defs><filter id="g" x="-40%" y="-40%" width="180%" height="180%"><feGaussianBlur stdDeviation="1.3" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>',
         '<linearGradient id="k" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#04050b"/><stop offset="1" stop-color="#0d1222"/></linearGradient></defs>',
         f'<rect width="{W}" height="{H}" rx="12" fill="url(#k)"/><g fill="#8b9cc8">']
    for _ in range(60):
        o.append(f'<text class="s z4" x="{random.randint(6, W-6)}" y="{random.randint(6, gy0-40)}" style="animation-delay:-{random.uniform(0,3):.1f}s">{random.choice(".+")}</text>')
    o.append('</g><g filter="url(#g)">')
    for n, wi in enumerate(active):
        tot = sum(weeks[wi]); s = math.sqrt(tot / mx)
        bx = gx0 + wi * (CELL + GAP) + CELL // 2
        by = random.randint(95, 120 + int(110 * (1 - s)))
        R = 22 + 68 * s; rays = int(8 + 14 * s); c1, c2 = random.sample(pal, 2)
        o.append(f'<g transform="translate({bx} {by})" style="--d:{n*STEP:.2f}s;--h:{gy0-by}px" fill="{c1}">')
        o.append(f'<g class="r"><rect x="-4" y="-4" width="8" height="8" rx="2" fill="{c1}"/><text class="z4" y="9" fill="#ffe9b0">:</text><text class="z4" y="16" fill="#ffe9b0">.</text></g>')
        o.append(f'<circle class="f" r="{8+14*s:.0f}" fill="{c1}"/>')
        big = 1 if s > .55 else 2
        for i in range(rays):
            a = 2*math.pi*i/rays + random.uniform(-.06, .06); r = R*random.uniform(.85, 1.05); deg = round(math.degrees(a)+90)
            fill = "" if i % 2 else f' fill="{c2}"'
            for f, g, z in ((1, "|", big), (.66, "!", big+1), (.38, ":", big+2)):
                if s < .45 and g == ":": continue
                o.append(f'<text class="p z{z}"{fill} style="--x:{r*f*math.cos(a):.0f};--y:{r*f*math.sin(a):.0f};--a:{deg}">{g}</text>')
        o.append('</g>')
    o.append('</g>')
    # the graph itself, living at the bottom; a week's cells flash white when it launches
    order = {wi: n for n, wi in enumerate(active)}
    for wi, w in enumerate(weeks):
        for di, c in enumerate(w):
            q = 0 if c == 0 else min(4, 1 + int(3 * c / mx + .5))
            anim = f' class="k" style="--c:{lvl[q]};--d:{order[wi]*STEP:.2f}s"' if c and wi in order else ""
            o.append(f'<rect x="{gx0 + wi*(CELL+GAP)}" y="{gy0 + di*(CELL+GAP)}" width="{CELL}" height="{CELL}" rx="2" fill="{lvl[q]}"{anim}/>')
    total = sum(map(sum, weeks))
    o.append(f'<text x="{W//2}" y="{H-8}" font-size="10" fill="#6b7a9f" letter-spacing="3">{total} CONTRIBUTIONS · EVERY WEEK IS A FIREWORK</text></svg>')
    return "".join(o)

if __name__ == "__main__":
    user, out = sys.argv[1], sys.argv[2]
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    open(out, "w").write(build(fetch(user)))
    print("wrote", out)
