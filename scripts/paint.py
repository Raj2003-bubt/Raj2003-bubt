"""Paints every picture on this profile in the style of Bangladeshi rickshaw art.

Runs daily in GitHub Actions. The garden (assets/garden.svg) uses live GitHub data;
the other panels only change when this file does.
Local preview: npm i --no-save @fontsource/atma @fontsource/hind-siliguri && python3 scripts/paint.py --sample
"""
import base64, datetime as dt, io, json, math, os, re, sys, urllib.request
from fontTools import subset
from fontTools.ttLib import TTFont

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
LOGIN = os.environ.get("PROFILE_LOGIN", "Raj2003-bubt")
FONTS = os.environ.get("FONT_DIR", os.path.join(ROOT, "node_modules", "@fontsource"))

NIGHT, INK, PINK, MARI, VERM, LEAF, SKY, WHITE = "#131a52", "#0a0e33", "#ff2f7d", "#ffb600", "#ee3b1c", "#12a35c", "#1cb6dc", "#fff7e3"
PAINTS = [PINK, MARI, LEAF, SKY, VERM]
SKIN = "#7d4527"

CSS = """
.sp{animation:sp 9s linear infinite}.slow{animation-duration:90s}.fast{animation-duration:2.4s}.rev{animation-direction:reverse}
.bob{animation:bob 3.6s ease-in-out infinite alternate}.sway{animation:sway 3.2s ease-in-out infinite alternate}
.flow{animation:flow 5s linear infinite}.pop{animation:pop .7s cubic-bezier(.2,1.2,.4,1) backwards}
.puls{animation:puls 1.3s ease-in-out infinite alternate}
@keyframes sp{to{transform:rotate(360deg)}}
@keyframes bob{from{transform:translateY(-5px)}to{transform:translateY(6px)}}
@keyframes sway{from{transform:rotate(-3.5deg)}to{transform:rotate(3.5deg)}}
@keyframes flow{to{transform:translateX(-80px)}}
@keyframes pop{from{transform:scale(0)}}
@keyframes puls{from{transform:scale(.86)}to{transform:scale(1.06)}}
"""
STILL = "@media (prefers-reduced-motion:reduce){*{animation:none!important}}"


# ---------- type ----------
def face(family, file, text, weight, rng):
    chars = "".join(sorted({c for c in text if (ord(c) >= 0x980) == ("bengali" in file)}))
    if not chars:
        return ""
    f = TTFont(os.path.join(FONTS, file), recalcTimestamp=False)
    s = subset.Subsetter(subset.Options(layout_features=["*"], hinting=False))
    s.populate(text=chars + " ")
    s.subset(f)
    f.flavor = "woff2"
    b = io.BytesIO()
    f.save(b)
    data = base64.b64encode(b.getvalue()).decode()
    return f"@font-face{{font-family:{family};font-weight:{weight};src:url(data:font/woff2;base64,{data});unicode-range:{rng}}}"


def save(name, w, h, body, label, css="", r=22):
    plain = re.sub(r"<[^>]+>", "", " ".join(re.findall(r"<text.*?</text>", body, re.S)))
    fonts = ""
    for fam, d, wt in (("Atma", "atma", 700), ("Hind", "hind-siliguri", 600)):
        for sub, rng in (("latin", "U+0-97F"), ("bengali", "U+980-9FF")):
            fonts += face(fam, f"{d}/files/{d}-{sub}-{wt}-normal.woff2", plain, wt, rng)
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="{label}">'
           f'<title>{label}</title><style>{fonts}{CSS}{css}{STILL}'
           f'.a{{font-family:Atma,"Trebuchet MS",sans-serif;font-weight:700}}.h{{font-family:Hind,"Segoe UI",sans-serif;font-weight:600}}</style>'
           f'<clipPath id="card"><rect width="{w}" height="{h}" rx="{r}"/></clipPath><g clip-path="url(#card)">{body}</g></svg>')
    p = os.path.join(ROOT, "assets", name)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        f.write(svg)


def text(x, y, s, size, fill=WHITE, cls="h", anchor="start", extra=""):
    return f'<text class="{cls}" x="{x:g}" y="{y:g}" font-size="{size}" fill="{fill}" text-anchor="{anchor}" {extra}>{s}</text>'


def sign(x, y, s, size, fill=MARI, side=VERM, anchor="middle"):
    """Sign-painter lettering: dark outline, coloured side, bright face."""
    d, sw = size * .055, size * .13
    line = f'stroke="{INK}" stroke-width="{sw:.1f}" stroke-linejoin="round"'
    out = text(x + d, y + d * 1.3, s, size, INK, "a", anchor, line) + text(x, y, s, size, INK, "a", anchor, line)
    for k in (1, .5):
        out += text(x + d * k, y + d * 1.3 * k, s, size, side, "a", anchor)
    return out + text(x, y, s, size, fill, "a", anchor)


# ---------- brushes ----------
def pol(cx, cy, r, deg):
    a = math.radians(deg)
    return cx + r * math.cos(a), cy + r * math.sin(a)


def petal(length, width, fill, deg=0, extra=""):
    return (f'<path d="M0,0C{width},{-length * .35:.1f} {width * .8:.1f},{-length * .8:.1f} 0,{-length}'
            f'C{-width * .8:.1f},{-length * .8:.1f} {-width},{-length * .35:.1f} 0,0Z" fill="{fill}" transform="rotate({deg:g})" {extra}/>')


def flower(r, a, b, core=WHITE, n=8):
    s = "".join(petal(r, r * .34, a, i * 360 / n) for i in range(n))
    s += "".join(petal(r * .66, r * .2, b, (i + .5) * 360 / n) for i in range(n))
    return s + f'<circle r="{r * .2:.1f}" fill="{core}"/>'


def lotus(x, y, s, a=PINK, b="#ff86b3"):
    out = "".join(petal(100, 30, c, d) for d, c in ((-78, LEAF), (78, LEAF), (-56, a), (56, a), (-32, b), (32, b), (0, a)))
    out += "".join(petal(62, 14, WHITE, d) for d in (-32, 0, 32))
    return f'<g transform="translate({x},{y}) scale({s})">{out}</g>'


def border(w, h, step=40, r=21):
    """Rows of painted half-flowers around the panel edge."""
    out, k = "", 0
    nx, ny = round(w / step), round(h / step)
    pts = [(i * w / nx, 0) for i in range(nx)] + [(w, i * h / ny) for i in range(ny)]
    pts += [(w - i * w / nx, h) for i in range(nx)] + [(0, h - i * h / ny) for i in range(ny)]
    for x, y in pts:
        c = PAINTS[k % 5]
        out += (f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="{c}" stroke="{INK}" stroke-width="2"/>'
                f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r * .62:.1f}" fill="{WHITE}"/><circle cx="{x:.1f}" cy="{y:.1f}" r="{r * .36:.1f}" fill="{PAINTS[(k + 2) % 5]}"/>')
        k += 1
    return out


def rays(cx, cy, r, a, b, n=24):
    out = f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{a}"/><g transform="translate({cx},{cy})"><g class="sp slow">'
    for i in range(n):
        x1, y1 = pol(0, 0, r, i * 360 / n)
        x2, y2 = pol(0, 0, r, (i + .5) * 360 / n)
        out += f'<path d="M0,0L{x1:.0f},{y1:.0f}L{x2:.0f},{y2:.0f}Z" fill="{b}"/>'
    return out + "</g></g>"


def waves(y, w, color, n=3, gap=16, op=1.0):
    out = ""
    for k in range(n):
        d = f"M-80,{y + k * gap}" + "q20,-11 40,0t40,0" + "t40,0t40,0" * (w // 80 + 2)
        out += f'<path class="flow" style="animation-duration:{5 + k * 1.6}s" d="{d}" fill="none" stroke="{color}" stroke-width="4" stroke-linecap="round" opacity="{op}"/>'
    return out


def wheel(x, y, r, cls="fast"):
    s = f'<circle r="{r}" fill="none" stroke="{INK}" stroke-width="7"/><circle r="{r - 5}" fill="none" stroke="{MARI}" stroke-width="2.5"/>'
    s += "".join(f'<path d="M0,0L{pol(0, 0, r - 5, i * 30)[0]:.1f},{pol(0, 0, r - 5, i * 30)[1]:.1f}" stroke="{WHITE}" stroke-width="1.8"/>' for i in range(12))
    s += flower(r * .42, PINK, MARI, n=6)
    return f'<g transform="translate({x},{y})"><g class="sp {cls}">{s}</g></g>'


HIP, CRANK, CR, SEG, STEPS = (96, -118), (112, -42), 14, 47, 12


def leg_css(name, phase):
    """Two-bone leg solved for each crank position, so the rider really pedals."""
    th, sh = [], []
    for i in range(STEPS + 1):
        fx, fy = pol(*CRANK, CR, phase + 360 * i / STEPS)
        dx, dy = fx - HIP[0], fy - HIP[1]
        dist = min(math.hypot(dx, dy), 2 * SEG - .1)
        base = math.degrees(math.atan2(-dx, dy))
        bend = math.degrees(math.acos(dist / (2 * SEG)))
        th.append(base - bend); sh.append(2 * bend)
    out = ""
    for tag, vals in (("t", th), ("s", sh)):
        frames = "".join(f"{100 * i / STEPS:.2f}%{{transform:rotate({v:.1f}deg)}}" for i, v in enumerate(vals))
        out += f"@keyframes {name}{tag}{{{frames}}}.{name}{tag}{{transform:rotate({vals[0]:.1f}deg);animation:{name}{tag} 2.4s linear infinite}}"
    return out


RIDE_CSS = leg_css("la", 0) + leg_css("lb", 180)


def leg(name, tone):
    bone = f'<path d="M0,0V{SEG}" stroke-width="%d" stroke-linecap="round" stroke="%s"/>'
    return (f'<g transform="translate({HIP[0]},{HIP[1]})"><g class="{name}t">{bone % (15, tone)}<g transform="translate(0,{SEG})"><g class="{name}s">'
            f'{bone % (9, SKIN)}<path d="M-4,{SEG}h15" stroke="{INK}" stroke-width="7" stroke-linecap="round"/></g></g></g></g>')


def rickshaw():
    """Side view, wheels on y=0, facing right."""
    s = leg("lb", "#0b7a45") + wheel(0, -44, 44) + wheel(196, -44, 44)
    s += f'<path d="M0,-44L112,-42L95,-104L166,-112L112,-42M160,-140L196,-44M95,-104L92,-114" fill="none" stroke="{VERM}" stroke-width="6" stroke-linejoin="round" stroke-linecap="round"/>'
    s += f'<path d="M160,-140l-16,-3M80,-116h28" stroke="{INK}" stroke-width="7" stroke-linecap="round"/>'
    px, py, hood = -22, -104, 84
    for i in range(7):
        a1, a2 = 178 + i * 23, 178 + (i + 1) * 23
        x1, y1 = pol(px, py, hood, a1); x2, y2 = pol(px, py, hood, a2); mx, my = pol(px, py, hood * 1.12, (a1 + a2) / 2)
        dx, dy = pol(px, py, hood * .84, (a1 + a2) / 2)
        s += (f'<path d="M{px},{py}L{x1:.1f},{y1:.1f}Q{mx:.1f},{my:.1f} {x2:.1f},{y2:.1f}Z" fill="{PAINTS[i % 5]}" stroke="{INK}" stroke-width="2.5" stroke-linejoin="round"/>'
              f'<circle cx="{dx:.1f}" cy="{dy:.1f}" r="5.5" fill="{WHITE}"/>')
    s += f'<path d="M-62,-104H52L44,-62Q0,-50 -54,-62Z" fill="{PINK}" stroke="{INK}" stroke-width="3" stroke-linejoin="round"/><path d="M-66,-106H58" stroke="{MARI}" stroke-width="10" stroke-linecap="round"/>'
    s += "".join(f'<g transform="translate({x},-80)">{flower(12, MARI, VERM, n=6)}</g>' for x in (-34, -4, 26))
    s += "".join(f'<path d="M{x},-100v11" stroke="{SKY if i % 2 else WHITE}" stroke-width="4" stroke-linecap="round"/>' for i, x in enumerate(range(-58, 56, 9)))
    s += f'<circle cx="{CRANK[0]}" cy="{CRANK[1]}" r="11" fill="{INK}"/>' + leg("la", LEAF)
    s += (f'<path d="M96,-116L116,-162" stroke="{SKY}" stroke-width="25" stroke-linecap="round"/><path d="M117,-160L130,-136L148,-143" fill="none" stroke="{SKIN}" stroke-width="8" stroke-linecap="round" stroke-linejoin="round"/>'
          f'<circle cx="126" cy="-187" r="13" fill="{SKIN}"/><path d="M112,-186a14,14 0 0 1 27,-6q-13,4 -20,0q-3,5 -7,6Z" fill="{INK}"/><path d="M107,-168q12,8 22,-1l-3,9q-10,5 -19,0Z" fill="{VERM}"/>')
    return s


def ride(y, scale, w, secs, name="ride"):
    css = f"@keyframes {name}{{from{{transform:translateX({-240 * scale:.0f}px)}}to{{transform:translateX({w + 130 * scale:.0f}px)}}}}.{name}{{animation:{name} {secs}s linear infinite;animation-delay:-{secs * .3:.1f}s}}"
    return css, f'<g transform="translate(0,{y})"><g class="{name}"><g transform="scale({scale})">{rickshaw()}</g></g></g>'


def rocket(x, y, s, deg=0):
    f = "".join(f'<g class="puls">{petal(l, wd, c, 180)}</g>' for l, wd, c in ((70, 20, VERM), (48, 13, MARI), (26, 7, WHITE)))
    return (f'<g transform="translate({x},{y}) rotate({deg}) scale({s})">{f}<path d="M-20,-14L-42,14L-18,6ZM20,-14L42,14L18,6Z" fill="{PINK}" stroke="{INK}" stroke-width="3" stroke-linejoin="round"/>'
            f'<path d="M0,-118C30,-84 28,-30 18,8H-18C-28,-30 -30,-84 0,-118Z" fill="{WHITE}" stroke="{INK}" stroke-width="3"/><path d="M0,-118C13,-103 20,-88 23,-74H-23C-20,-88 -13,-103 0,-118Z" fill="{VERM}"/>'
            f'<circle cy="-50" r="11" fill="{SKY}" stroke="{INK}" stroke-width="3"/><path d="M-22,-18H22" stroke="{LEAF}" stroke-width="8"/></g>')


def boat(x, y, s, mark=""):
    return (f'<g transform="translate({x},{y}) scale({s})"><g class="bob"><path d="M4,-12V-120" stroke="{INK}" stroke-width="5"/>'
            f'<path d="M8,-116Q82,-88 66,-24H8Z" fill="{PINK}" stroke="{INK}" stroke-width="3"/><path d="M8,-92Q54,-76 71,-66M8,-50H70" stroke="{MARI}" stroke-width="7" fill="none"/>'
            f'<path d="M0,-108Q-48,-74 -42,-24H0Z" fill="{MARI}" stroke="{INK}" stroke-width="3"/>{mark}'
            f'<path d="M-104,-34Q-70,-8 0,-10Q70,-8 112,-40Q84,24 0,24Q-78,24 -104,-34Z" fill="{VERM}" stroke="{INK}" stroke-width="3"/>'
            + "".join(f'<circle cx="{i}" cy="7" r="5" fill="{WHITE}"/>' for i in range(-54, 60, 18)) + "</g></g>")


def palm(x, y, s):
    leaves = "".join(petal(74, 13, LEAF if i % 2 else "#0b7a45", d) for i, d in enumerate((-112, -78, -44, -12, 22, 54, 86, 116)))
    return f'<g transform="translate({x},{y}) scale({s})"><path d="M-7,0Q8,-70 0,-140L9,-140Q20,-70 9,0Z" fill="{INK}"/><g transform="translate(4,-138)"><g class="sway">{leaves}<circle r="9" fill="{MARI}"/></g></g></g>'


def hut(x, y, s):
    return (f'<g transform="translate({x},{y}) scale({s})"><path d="M-44,0V-40H44V0Z" fill="{MARI}" stroke="{INK}" stroke-width="3"/><path d="M-62,-36Q0,-104 62,-36Z" fill="{VERM}" stroke="{INK}" stroke-width="3"/>'
            f'<path d="M-11,0V-28H11V0Z" fill="{NIGHT}"/><circle cx="-28" cy="-20" r="6" fill="{WHITE}"/><circle cx="28" cy="-20" r="6" fill="{WHITE}"/></g>')


# ---------- panels ----------
def header():
    W, H = 1200, 580
    b = rays(600, 250, 760, "#ff7a1a", "#ff9a1f", 28)
    b += f'<circle cx="600" cy="250" r="245" fill="{MARI}"/><circle cx="600" cy="250" r="212" fill="#ffd24a"/>'
    for i, (x, y) in enumerate(((150, 104), (206, 76), (330, 104), (880, 96), (1010, 84))):
        b += f'<g class="bob" style="animation-delay:-{i * .7}s"><path d="M{x - 18},{y}q9,-13 18,0q9,-13 18,0" fill="none" stroke="{INK}" stroke-width="4.5" stroke-linecap="round"/></g>'
    b += f'<path d="M0,420Q150,372 330,414T700,404T1200,408V480H0Z" fill="{LEAF}"/>'
    b += palm(92, 424, 1.05) + palm(286, 422, .74) + hut(188, 424, 1.05)
    b += f'<path d="M905,416v-52h34v-26h30v44h26v-66h32v46h30v54Z" fill="{NIGHT}"/>' + "".join(
        f'<rect x="{x}" y="{y}" width="7" height="9" fill="{MARI}"/>' for x, y in ((915, 374), (927, 390), (948, 350), (957, 372), (978, 390), (1004, 330), (1014, 352), (1004, 376), (1038, 374)))
    b += f'<g class="bob">{rocket(1106, 296, 1.05, 14)}</g>'
    b += f'<rect y="416" width="{W}" height="78" fill="{SKY}"/>' + waves(432, W, WHITE, 3, 18, .75)
    b += boat(470, 446, .52) + boat(760, 452, .44)
    b += f'<rect y="488" width="{W}" height="92" fill="{NIGHT}"/><path d="M0,488H1200" stroke="{WHITE}" stroke-width="5"/><path d="M0,540H1200" stroke="{MARI}" stroke-width="4" stroke-dasharray="34 26"/>'
    # name plate
    b += f'<path d="M392,72H808L784,103L808,134H392L416,103Z" fill="{LEAF}" stroke="{INK}" stroke-width="4" stroke-linejoin="round"/>'
    b += text(600, 118, "ফাহিম আলী রাজ", 44, WHITE, "a", "middle")
    b += sign(588, 262, "Fahim Ali Raj", 146)
    b += f'<path d="M262,310H938L912,341L938,372H262L288,341Z" fill="{PINK}" stroke="{INK}" stroke-width="4" stroke-linejoin="round"/>'
    roles = ["Software developer from Bangladesh", "Researching safer AI and security", "CSE undergraduate at BUBT, Dhaka"]
    for i, s in enumerate(roles):
        b += f'<g class="role r{i}">{text(600, 353, s, 33, WHITE, "h", "middle")}</g>'
    css = ("@keyframes role{0%,30%{opacity:1}33.4%,96.6%{opacity:0}100%{opacity:1}}.role{animation:role 12s infinite}.r1{animation-delay:-8s}.r2{animation-delay:-4s}"
           "@media (prefers-reduced-motion:reduce){.r1,.r2{opacity:0}}")
    rc, rg = ride(560, .92, W, 26)
    b += rg + border(W, H)
    b += lotus(66, 560, .62) + lotus(1134, 560, .62)
    save("header.svg", W, H, b, "Fahim Ali Raj. Software developer from Bangladesh, researching safer AI and security, CSE undergraduate at BUBT. Painted like the back panel of a Dhaka rickshaw.", css + RIDE_CSS + rc)


def stack():
    W, H = 1200, 560
    b = f'<rect width="{W}" height="{H}" fill="#0d6f86"/>' + rays(600, 760, 980, "#0d6f86", "#0f7b93", 40)
    rows = [("I write", ["Java", "Python", "JavaScript", "C", "HTML, CSS"]),
            ("I build with", ["JavaFX", "WebGL", "Flex &amp; Bison", "Maven", "GitHub Actions"]),
            ("I study", ["AI security", "Model calibration", "Phishing signals", "Uncertainty"])]
    k = 0
    for r, (name, tags) in enumerate(rows):
        y0, x0, x1, sag = 78 + r * 158, 40, 1160, 34
        rope = lambda x: y0 + sag * 4 * ((x - x0) / (x1 - x0)) * (1 - (x - x0) / (x1 - x0))
        b += f'<path d="M{x0},{y0}Q600,{y0 + 2 * sag} {x1},{y0}" fill="none" stroke="{INK}" stroke-width="7"/>'
        for i in range(57):
            x = x0 + i * 20
            b += f'<circle cx="{x}" cy="{rope(x):.1f}" r="10" fill="{(MARI, "#ff8a00")[i % 2]}"/><circle cx="{x}" cy="{rope(x):.1f}" r="4" fill="{(VERM, MARI)[i % 2]}"/>'
        b += sign(62, y0 + 82, name, 40, WHITE, PINK, "start")
        sizes = [max(112, len(t.replace("&amp;", "&")) * 11.8 + 38) for t in tags]
        free = (1150 - 300 - sum(sizes)) / max(1, len(tags) - 1)
        x = 300
        for t, w in zip(tags, sizes):
            cx = x + w / 2; y = rope(cx); c = PAINTS[k % 5]
            tone = INK if c in (MARI, SKY) else WHITE
            b += (f'<g transform="translate({cx:.1f},{y:.1f})"><g class="sway" style="animation-delay:-{k * .47 % 3.2:.2f}s"><path d="M0,0V26" stroke="{INK}" stroke-width="4"/>'
                  f'<path d="M{-w / 2:.1f},26H{w / 2:.1f}V82L{w / 2 - 14:.1f},96H{-w / 2 + 14:.1f}L{-w / 2:.1f},82Z" fill="{c}" stroke="{INK}" stroke-width="4" stroke-linejoin="round"/>'
                  f'<path d="M{-w / 2 + 9:.1f},35H{w / 2 - 9:.1f}V78L{w / 2 - 18:.1f},87H{-w / 2 + 18:.1f}L{-w / 2 + 9:.1f},78Z" fill="none" stroke="{WHITE}" stroke-width="2" opacity=".8"/>'
                  + text(0, 70, t, 26, tone, "h", "middle") + f'<g transform="translate(0,26)">{flower(13, WHITE, c, MARI, 6)}</g></g></g>')
            x += w + free; k += 1
    save("stack.svg", W, H, b, "I write Java, Python, JavaScript, C, HTML and CSS. I build with JavaFX, WebGL, Flex and Bison, Maven, GitHub Actions. I study AI security, model calibration, phishing signals, uncertainty.")


def art_capzoryx():
    taka = text(36, -56, "৳", 46, WHITE, "a", "middle")
    return (rays(240, 150, 330, "#ff7a1a", MARI, 20) + f'<circle cx="240" cy="150" r="74" fill="#ffe07a"/><rect y="128" width="480" height="70" fill="{SKY}"/>'
            + boat(240, 140, .98, taka) + waves(152, 480, WHITE, 2, 18, .85))


def art_trajectiq():
    s = f'<rect width="480" height="190" fill="#241a78"/>' + "".join(f'<g transform="translate({x},{y})"><g class="puls" style="animation-delay:-{x % 13 / 10}s">{flower(r, WHITE, MARI, VERM, 4)}</g></g>'
        for x, y, r in ((52, 44, 13), (120, 118, 9), (176, 36, 9), (318, 142, 10), (440, 46, 13), (398, 126, 8), (30, 150, 8)))
    s += f'<g transform="translate(240,176)">' + "".join(f'<circle r="{r}" fill="none" stroke="{c}" stroke-width="3" stroke-dasharray="4 11" stroke-linecap="round"/>' for r, c in ((92, SKY), (142, PINK)))
    s += f'<circle r="54" fill="{LEAF}" stroke="{INK}" stroke-width="4"/><path d="M-50,-20Q-18,-46 10,-22T52,-14M-54,4Q-14,-12 20,8T53,8" fill="none" stroke="{MARI}" stroke-width="8"/>'
    return s + f'<g class="sp slow" style="animation-duration:16s"><g transform="translate(0,-92)">{rocket(-28, 0, .5, 90)}</g><circle cy="142" r="15" fill="{MARI}" stroke="{INK}" stroke-width="3"/></g></g>'


def art_agronova():
    s = f'<rect width="480" height="190" fill="#ffd24a"/>' + rays(390, 40, 60, VERM, "#ff7a1a", 14) + f'<path d="M0,110Q120,82 250,106T480,98V200H0Z" fill="{LEAF}"/>'
    for i in range(7):
        s += f'<path d="M{i * 90 - 60},200L{190 + i * 18},106" stroke="#0b7a45" stroke-width="8"/>'
    for x in (36, 92, 392, 446):
        s += f'<g transform="translate({x},176)"><g class="sway">' + "".join(petal(l, 11, c, d) for l, c, d in ((50, "#0b7a45", -34), (50, "#0b7a45", 34), (66, "#8fdc3c", 0))) + f'<g transform="translate(0,-62)">{flower(15, PINK, WHITE, MARI, 6)}</g></g></g>'
    s += (f'<g class="bob"><path d="M262,84V34" stroke="{INK}" stroke-width="6"/><rect x="240" y="16" width="46" height="26" rx="6" fill="{SKY}" stroke="{INK}" stroke-width="4"/><circle cx="263" cy="29" r="7" fill="{INK}"/>'
          f'<path d="M160,124V94L186,78H296L324,98V124Z" fill="{PINK}" stroke="{INK}" stroke-width="4" stroke-linejoin="round"/><path d="M172,104H314" stroke="{MARI}" stroke-width="8"/></g>')
    return s + "".join(wheel(x, 142, 27) for x in (182, 242, 302))


def art_phishguard():
    s = f'<rect width="480" height="190" fill="#0a7fa6"/>' + waves(26, 480, "#8fe3f5", 2, 18, .7)
    s += "".join(f'<g transform="translate({x},196)"><g class="sway" style="animation-delay:-{x % 7 / 3:.1f}s">' + "".join(petal(l, 9, c, d) for l, c, d in ((70, LEAF, -14), (52, "#0b7a45", 16), (40, LEAF, -40))) + "</g></g>" for x in (40, 128, 420))
    s += f'<g class="bob"><path d="M352,0V92a22,22 0 1 1 -44,0v-8" fill="none" stroke="{INK}" stroke-width="11" stroke-linecap="round"/><path d="M352,0V92a22,22 0 1 1 -44,0v-8" fill="none" stroke="{WHITE}" stroke-width="5" stroke-linecap="round"/><path d="M308,72l-9,18h18Z" fill="{WHITE}" stroke="{INK}" stroke-width="3"/><circle cx="352" cy="34" r="13" fill="{VERM}" stroke="{INK}" stroke-width="3"/></g>'
    scales = "".join(f'<path d="M{x},{y}q11,11 0,22" fill="none" stroke="{WHITE}" stroke-width="3"/>' for x, y in ((112, 92), (134, 80), (134, 104), (156, 72), (156, 94), (156, 116), (178, 82), (178, 106)))
    return s + (f'<g class="bob" style="animation-delay:-1.4s"><path d="M92,104L42,66Q58,104 42,142Z" fill="{MARI}" stroke="{INK}" stroke-width="4" stroke-linejoin="round"/><path d="M138,66Q168,34 196,62Z" fill="{MARI}" stroke="{INK}" stroke-width="4" stroke-linejoin="round"/>'
                f'<path d="M80,104Q150,30 252,104Q150,178 80,104Z" fill="{VERM}" stroke="{INK}" stroke-width="4"/><path d="M204,68Q184,104 204,140" fill="none" stroke="{MARI}" stroke-width="7"/>{scales}'
                f'<circle cx="222" cy="94" r="10" fill="{WHITE}"/><circle cx="224" cy="94" r="5" fill="{INK}"/></g>')


def art_vortex():
    s = f'<rect width="480" height="190" fill="#5b1a86"/><g transform="translate(240,176)">'
    for i in range(17):
        d = -88 + i * 11
        ln = 128 + 26 * math.cos(math.radians(d * 1.1))
        s += (f'<g transform="rotate({d})"><g class="puls" style="animation-duration:{.7 + (i * 7 % 5) * .17:.2f}s;animation-delay:-{i * .31 % 1.4:.2f}s">{petal(ln, 15, LEAF if i % 2 else "#0fbf8f")}'
              f'<circle cy="{-ln + 26:.0f}" r="11" fill="{MARI}"/><circle cy="{-ln + 26:.0f}" r="7" fill="{SKY}"/><circle cy="{-ln + 26:.0f}" r="3.5" fill="{INK}"/></g></g>')
    s += f'<path d="M-34,22C-46,-22 -20,-34 -12,-62C-6,-90 26,-88 24,-66C22,-44 42,-20 34,22Z" fill="#1546c8" stroke="{INK}" stroke-width="4"/><path d="M23,-72L44,-63L23,-58Z" fill="{MARI}" stroke="{INK}" stroke-width="2.5"/>'
    s += "".join(f'<path d="M6,-82L{x},-104" stroke="{WHITE}" stroke-width="3"/><circle cx="{x}" cy="-106" r="4.5" fill="{PINK}"/>' for x in (-6, 6, 18))
    return s + f'<circle cx="10" cy="-68" r="5.5" fill="{WHITE}"/><circle cx="11" cy="-68" r="2.8" fill="{INK}"/><path d="M-16,-12Q2,6 20,-12M-20,6Q2,24 24,6" fill="none" stroke="{MARI}" stroke-width="4"/></g>'


def art_queryguard():
    s = f'<rect width="480" height="190" fill="#c21558"/>' + rays(240, 200, 300, "#c21558", "#d42267", 22) + f'<path d="M0,172Q240,142 480,172V200H0Z" fill="{LEAF}"/>'
    root, mids = (240, 122), [(116, 84), (240, 76), (364, 84)]
    leaves = [(56, 44, 0), (146, 30, 0), (240, 30, 1), (334, 30, 2), (424, 44, 2)]
    s += f'<path d="M226,176Q236,150 232,122H248Q246,150 256,176Z" fill="{INK}"/>'
    s += "".join(f'<path d="M{root[0]},{root[1]}Q{(root[0] + x) / 2:.0f},{root[1] - 4} {x},{y}" fill="none" stroke="{INK}" stroke-width="9" stroke-linecap="round"/>' for x, y in mids)
    s += "".join(f'<path d="M{mids[m][0]},{mids[m][1]}L{x},{y}" stroke="{INK}" stroke-width="6" stroke-linecap="round"/>' for x, y, m in leaves)
    s += "".join(f'<g transform="translate({x},{y})"><g class="sway">{"".join(petal(30, 9, "#8fdc3c", d) for d in (-120, -60, 60, 120))}</g></g>' for x, y in mids)
    for x, y, lab, c in ((*root, "SELECT", MARI), (*mids[0], "name", WHITE), (*mids[1], "FROM", MARI), (*mids[2], "WHERE", MARI)):
        w = len(lab) * 11 + 24
        s += f'<rect x="{x - w / 2}" y="{y - 14}" width="{w}" height="28" rx="14" fill="{c}" stroke="{INK}" stroke-width="3"/>' + text(x, y + 6, lab, 17, INK, "h", "middle")
    return s + "".join(f'<g transform="translate({x},{y})"><g class="puls" style="animation-delay:-{i * .4:.1f}s">{flower(20, PAINTS[(i + 1) % 5], WHITE, MARI, 7)}</g></g>' for i, (x, y, _) in enumerate(leaves))


CARDS = [
    ("capzoryx", "Capzoryx", art_capzoryx, ["AI finance copilot for small shops.", "Shows weeks ahead if cash runs short."], "Python, team project", VERM),
    ("trajectiq", "Trajectiq", art_trajectiq, ["Design a spacecraft, fly the mission,", "find out why it failed. NASA Space Apps."], "React, 3D, team project", SKY),
    ("agronova", "AgroNova", art_agronova, ["A farm rover you drive from a phone.", "I worked on web, dashboard and AI."], "JavaScript, ESP32, team project", LEAF),
    ("phishguard", "PhishGuard", art_phishguard, ["Inspects a website and explains every", "phishing signal it finds."], "Python, CustomTkinter", MARI),
    ("vortex", "Vortex", art_vortex, ["Changes your voice live, with ten", "presets and a moving waveform."], "Java, JavaFX, academic project", PINK),
    ("queryguard", "QueryGuard", art_queryguard, ["A mini SQL compiler that catches your", "mistakes before a database does."], "C, Flex, Bison", MARI),
]


def cards():
    for slug, name, art, lines, tech, c in CARDS:
        W, H = 480, 360
        b = f'<rect width="{W}" height="{H}" fill="{NIGHT}"/><svg width="{W}" height="190" viewBox="0 0 480 190">{art()}</svg>'
        for i in range(17):
            b += f'<circle cx="{i * 30}" cy="190" r="17" fill="{PAINTS[i % 5]}" stroke="{INK}" stroke-width="2"/><circle cx="{i * 30}" cy="190" r="8" fill="{WHITE}"/>'
        b += f'<rect y="190" width="{W}" height="{H - 190}" fill="{NIGHT}"/><path d="M0,190H480" stroke="{MARI}" stroke-width="5"/>'
        b += sign(26, 242, name, 44, WHITE, c if c != MARI else VERM, "start")
        b += "".join(text(26, 278 + i * 28, t, 23, WHITE) for i, t in enumerate(lines)) + text(26, 342, tech, 20, MARI)
        b += f'<rect x="4" y="4" width="{W - 8}" height="{H - 8}" rx="19" fill="none" stroke="{MARI}" stroke-width="8"/>'
        save(f"projects/{slug}.svg", W, H, b, f"{name}: {' '.join(lines)} {tech}.")


def medals():
    W, H = 1200, 430
    b = f'<rect width="{W}" height="{H}" fill="#a80f4d"/>' + rays(600, 150, 900, "#a80f4d", "#b8175a", 36)
    items = [("Champion", ["Project Showcase, EEE Tech Fest 2.0", "with Team AgroNova, BUBT, 2026"], MARI, "1"),
             ("2nd Runner-Up", ["BUBT AI Talent Hunt 2026", "Senior category, solo data contest"], SKY, "3"),
             ("Paper presented", ["IEEE CSDE 2026, Cox&#8217;s Bazar", "Testing prompt-injection detectors"], "#7be08f", "")]
    for i, (t, lines, c, mark) in enumerate(items):
        x = 212 + i * 388
        b += f'<g transform="translate({x},140)"><path d="M-34,40L-58,128L-30,112L-12,132L0,60L12,132L30,112L58,128L34,40Z" fill="{LEAF}" stroke="{INK}" stroke-width="4" stroke-linejoin="round"/>'
        b += f'<g class="sp slow{" rev" if i % 2 else ""}" style="animation-duration:40s">' + "".join(petal(98, 20, PAINTS[(j + i) % 5], j * 24, f'stroke="{INK}" stroke-width="2"') for j in range(15)) + "</g>"
        b += f'<circle r="56" fill="{INK}"/><circle r="50" fill="{c}"/><circle r="41" fill="none" stroke="{WHITE}" stroke-width="3" stroke-dasharray="2 7" stroke-linecap="round"/>'
        b += text(0, 23, mark, 64, INK, "a", "middle") if mark else f'<path d="M-20,-26H10L22,-14V28H-20Z" fill="{WHITE}" stroke="{INK}" stroke-width="4" stroke-linejoin="round"/><path d="M-10,-8H8M-10,4H12M-10,16H12" stroke="{INK}" stroke-width="4" stroke-linecap="round"/>'
        b += "</g>" + sign(x, 326, t, 46, WHITE, VERM) + "".join(text(x, 364 + k * 30, s, 23, WHITE, "h", "middle") for k, s in enumerate(lines))
    save("medals.svg", W, H, b, "Champion, Project Showcase, EEE Tech Fest 2.0, with Team AgroNova. 2nd Runner-Up, BUBT AI Talent Hunt 2026, senior category. Paper presented at IEEE CSDE 2026 on testing prompt-injection detectors.")


def button(slug, label, c):
    w = round(len(label) * 14.5 + 104)
    b = f'<rect width="{w}" height="64" fill="{c}"/><rect x="5" y="5" width="{w - 10}" height="54" rx="15" fill="none" stroke="{WHITE}" stroke-width="3"/>'
    b += "".join(f'<g transform="translate({x},32)"><g class="sp">{flower(17, MARI, WHITE, VERM, 6)}</g></g>' for x in (30, w - 30)) + text(w / 2, 42, label, 27, WHITE, "a", "middle")
    save(f"{slug}.svg", w, 64, b, label, r=18)


# ---------- the garden: one flower per active day ----------
QUERY = "query($l:String!){user(login:$l){contributionsCollection{contributionCalendar{totalContributions weeks{contributionDays{date contributionCount weekday}}}}}}"


def calendar():
    if "--sample" in sys.argv:
        end = dt.date.today(); d = end - dt.timedelta(days=364 + (end.weekday() + 1) % 7); weeks = []
        while d <= end:
            wk = []
            for _ in range(7):
                if d <= end:
                    n = 0 if hash((d.toordinal() * 7919) % 101) % 5 else d.toordinal() % 13 + 1
                    wk.append({"date": d.isoformat(), "contributionCount": n, "weekday": (d.weekday() + 1) % 7})
                d += dt.timedelta(days=1)
            weeks.append({"contributionDays": wk})
        return {"totalContributions": sum(x["contributionCount"] for w in weeks for x in w["contributionDays"]), "weeks": weeks}
    req = urllib.request.Request("https://api.github.com/graphql", data=json.dumps({"query": QUERY, "variables": {"l": LOGIN}}).encode(),
                                 headers={"Authorization": "bearer " + os.environ["GITHUB_TOKEN"], "User-Agent": LOGIN})
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.load(r)
    if data.get("errors"):
        raise SystemExit(data["errors"])
    return data["data"]["user"]["contributionsCollection"]["contributionCalendar"]


def garden(cal):
    W, H = 1200, 560
    days = [d for w in cal["weeks"] for d in w["contributionDays"]]
    counts = [d["contributionCount"] for d in days]
    run = longest = 0
    for c in counts:
        run = run + 1 if c else 0
        longest = max(longest, run)
    b = f'<rect width="{W}" height="{H}" fill="#0f8a50"/>'
    b += f'<rect width="{W}" height="142" fill="{NIGHT}"/>'
    stats = [(cal["totalContributions"], "contributions"), (sum(1 for c in counts if c), "days in bloom"), (max(counts or [0]), "on the best day"), (longest, "days, longest streak")]
    for i, (v, l) in enumerate(stats):
        b += sign(150 + i * 300, 80, f"{v:,}", 66, PAINTS[i] if i != 2 else "#5fdc93", WHITE) + text(150 + i * 300, 120, l, 24, WHITE, "h", "middle")
    b += "".join(f'<circle cx="{i * 30}" cy="146" r="16" fill="{PAINTS[i % 5]}" stroke="{INK}" stroke-width="2"/><circle cx="{i * 30}" cy="146" r="7" fill="{WHITE}"/>' for i in range(41))
    n = len(cal["weeks"]); step = 1120 / n; x0 = 40 + step / 2; top = 200
    b += "".join(f'<path d="M0,{top + 13 + r * 27}H1200" stroke="#0c7a46" stroke-width="3"/>' for r in range(7))
    dots, blooms, stones, seen = "", "", "", None
    for wi, w in enumerate(cal["weeks"]):
        x = x0 + wi * step
        first = dt.date.fromisoformat(w["contributionDays"][0]["date"])
        if first.month != seen and wi < n - 1:
            if seen is not None or first.day <= 7:
                stones += (f'<path d="M{x - 25:.1f},440V412a25,25 0 0 1 50,0V440Z" fill="{WHITE}" stroke="{INK}" stroke-width="3"/><path d="M{x - 25:.1f},412a25,25 0 0 1 50,0Z" fill="{MARI}" stroke="{INK}" stroke-width="3"/>'
                           + text(x, 433, first.strftime("%b"), 20, INK, "h", "middle"))
            seen = first.month
        for d in w["contributionDays"]:
            y, c = top + d["weekday"] * 27, d["contributionCount"]
            if not c:
                dots += f'<path d="M{x:.1f},{y + 5}v-7m0,4l-4,-4m4,4l4,-4" stroke="#5fd08e" stroke-width="2.2" stroke-linecap="round" fill="none" opacity=".75"/>'
            else:
                k = PAINTS[(wi + d["weekday"]) % 5]
                k = WHITE if k == LEAF else k
                r = 11 + min(12, 3.4 * math.log2(c))
                blooms += f'<g transform="translate({x:.1f},{y})"><title>{d["date"]}: {c}</title><g class="pop" style="animation-delay:{wi * .035:.2f}s">{flower(r, k, MARI if k != MARI else VERM, INK, 8)}</g></g>'
    b += dots + stones + blooms
    b += f'<rect y="440" width="{W}" height="120" fill="{NIGHT}"/><path d="M0,440H1200" stroke="{WHITE}" stroke-width="5"/><path d="M0,506H1200" stroke="{MARI}" stroke-width="4" stroke-dasharray="34 26"/>'
    rc, rg = ride(538, .82, W, 22)
    save("garden.svg", W, H, b + rg, f"A year of GitHub contributions drawn as a garden: {cal['totalContributions']} contributions on {sum(1 for c in counts if c)} days, longest streak {longest} days. A rickshaw rides past.", RIDE_CSS + rc)


if __name__ == "__main__":
    header(); stack(); cards(); medals()
    button("email", "Email me", VERM); button("linkedin", "LinkedIn", "#0f66c2")
    garden(calendar())
    print("painted")
