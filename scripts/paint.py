"""Draws the panels on this profile. The rickshaw in the header is a nod to Dhaka's rickshaw art.

Runs in GitHub Actions (.github/workflows/paint.yml), which also draws the contribution snake.
Local preview: npm i --no-save @fontsource/hind-siliguri && python3 scripts/paint.py
"""
import base64, io, math, os, re
from fontTools import subset
from fontTools.ttLib import TTFont

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
FONTS = os.environ.get("FONT_DIR", os.path.join(ROOT, "node_modules", "@fontsource"))
NAVY, RAISED, LINE, DARK = "#0f1a3c", "#15224a", "#2c3c6e", "#0a1230"
IVORY, SOFT, MARI, RED, TEAL = "#f6efdf", "#aab6d6", "#eba63f", "#cc4a33", "#2f9488"
PAINTS, SKIN = [RED, MARI, TEAL, IVORY], "#8a5233"


def face(text, weight, sub, rng):
    chars = "".join(sorted({c for c in text if (ord(c) >= 0x980) == (sub == "bengali")}))
    if not chars:
        return ""
    f = TTFont(os.path.join(FONTS, f"hind-siliguri/files/hind-siliguri-{sub}-{weight}-normal.woff2"), recalcTimestamp=False)
    s = subset.Subsetter(subset.Options(layout_features=["*"], hinting=False))
    s.populate(text=chars + " ")
    s.subset(f)
    f.flavor = "woff2"
    b = io.BytesIO()
    f.save(b)
    data = base64.b64encode(b.getvalue()).decode()
    return f"@font-face{{font-family:Hind;font-weight:{weight};src:url(data:font/woff2;base64,{data});unicode-range:{rng}}}"


def save(name, w, h, body, label, css="", r=14, bg=NAVY):
    fonts = ""
    for wt in (500, 700):
        used = "".join(re.findall(rf'<text class="w{wt}"[^>]*>(.*?)</text>', body))
        fonts += face(used, wt, "latin", "U+0-97F") + face(used, wt, "bengali", "U+980-9FF")
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="{label}"><title>{label}</title>'
           f'<style>{fonts}text{{font-family:Hind,"Segoe UI",Helvetica,Arial,sans-serif}}.w500{{font-weight:500}}.w700{{font-weight:700}}{css}</style>'
           f'<clipPath id="c"><rect width="{w}" height="{h}" rx="{r}"/></clipPath><g clip-path="url(#c)"><rect width="{w}" height="{h}" fill="{bg}"/>{body}</g>'
           f'<rect x=".75" y=".75" width="{w - 1.5}" height="{h - 1.5}" rx="{r - .75}" fill="none" stroke="{LINE}" stroke-width="1.5"/></svg>')
    p = os.path.join(ROOT, "assets", name)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        f.write(svg)


def text(x, y, s, size, fill=IVORY, weight=500, anchor="start"):
    return f'<text class="w{weight}" x="{x:g}" y="{y:g}" font-size="{size}" fill="{fill}" text-anchor="{anchor}">{s}</text>'


WIDTHS = {}


def measure(s, size, weight=500):
    if weight not in WIDTHS:
        f = TTFont(os.path.join(FONTS, f"hind-siliguri/files/hind-siliguri-latin-{weight}-normal.woff2"))
        WIDTHS[weight] = f.getBestCmap(), f["hmtx"], f["head"].unitsPerEm
    cmap, hmtx, em = WIDTHS[weight]
    return sum(hmtx[cmap[ord(c)]][0] for c in s) * size / em


def chips(x, y, names, size, fill=RAISED, gap=8, pad=11):
    """A row of small labels, each as wide as its word."""
    out, h = "", size * 1.75
    for n in names:
        w = measure(n, size) + 2 * pad
        out += f'<rect x="{x:.1f}" y="{y}" width="{w:.1f}" height="{h:.1f}" rx="7" fill="{fill}" stroke="{LINE}" stroke-width="1.2"/>' + text(round(x + pad, 1), y + h * .69, n, size)
        x += w + gap
    return out


# ---------- the rickshaw ----------
def pol(cx, cy, r, deg):
    a = math.radians(deg)
    return cx + r * math.cos(a), cy + r * math.sin(a)


def flower(r, a, b, n=6):
    d = f"M0,0C{r * .36:.1f},{-r * .35:.1f} {r * .29:.1f},{-r * .8:.1f} 0,{-r}C{-r * .29:.1f},{-r * .8:.1f} {-r * .36:.1f},{-r * .35:.1f} 0,0Z"
    return "".join(f'<path d="{d}" fill="{a}" transform="rotate({i * 360 / n:g})"/>' for i in range(n)) + f'<circle r="{r * .3:.1f}" fill="{b}"/>'


def wheel(x, r=44):
    s = f'<circle r="{r}" fill="none" stroke="{DARK}" stroke-width="8"/><circle r="{r - 5}" fill="none" stroke="{IVORY}" stroke-width="2.5"/>'
    s += f'<path d="{"".join("M0,0L%.1f,%.1f" % pol(0, 0, r - 5, i * 30) for i in range(12))}" stroke="{SOFT}" stroke-width="1.8"/>'
    return f'<g transform="translate({x},{-r})"><g class="wheel">{s}{flower(15, MARI, RED)}</g></g>'


HIP, CRANK, CR, SEG, STEPS = (96, -118), (112, -42), 14, 47, 12


def leg_css(name, phase):
    """Two-bone leg solved for each crank position, so the rider really pedals."""
    th, sh = [], []
    for i in range(STEPS + 1):
        fx, fy = pol(*CRANK, CR, phase + 360 * i / STEPS)
        dx, dy = fx - HIP[0], fy - HIP[1]
        bend = math.degrees(math.acos(min(math.hypot(dx, dy), 2 * SEG - .1) / (2 * SEG)))
        th.append(math.degrees(math.atan2(-dx, dy)) - bend)
        sh.append(2 * bend)
    out = ""
    for tag, vals in (("t", th), ("s", sh)):
        frames = "".join(f"{100 * i / STEPS:.2f}%{{transform:rotate({v:.1f}deg)}}" for i, v in enumerate(vals))
        out += f"@keyframes {name}{tag}{{{frames}}}.{name}{tag}{{transform:rotate({vals[0]:.1f}deg);animation:{name}{tag} 3s linear infinite}}"
    return out


def leg(name, tone):
    bone = f'<path d="M0,0V{SEG}" stroke-width="%d" stroke-linecap="round" stroke="%s"/>'
    return (f'<g transform="translate({HIP[0]},{HIP[1]})"><g class="{name}t">{bone % (15, tone)}<g transform="translate(0,{SEG})"><g class="{name}s">'
            f'{bone % (9, SKIN)}<path d="M-4,{SEG}h15" stroke="{DARK}" stroke-width="7" stroke-linecap="round"/></g></g></g></g>')


def rickshaw():
    s = leg("lb", "#1f6f66") + wheel(0) + wheel(196)
    s += f'<path d="M0,-44L112,-42L95,-104L166,-112L112,-42M160,-140L196,-44M95,-104L92,-114" fill="none" stroke="{RED}" stroke-width="6" stroke-linejoin="round" stroke-linecap="round"/>'
    s += f'<path d="M160,-140l-16,-3M80,-116h28" stroke="{SOFT}" stroke-width="7" stroke-linecap="round"/>'
    for i in range(7):
        p = [v for r, a in ((84, 178), (94, 189.5), (84, 201)) for v in pol(-22, -104, r, a + i * 23)]
        s += f'<path d="M-22,-104L{p[0]:.1f},{p[1]:.1f}Q{p[2]:.1f},{p[3]:.1f} {p[4]:.1f},{p[5]:.1f}Z" fill="{(RED, MARI, TEAL)[i % 3]}" stroke="{DARK}" stroke-width="2.5" stroke-linejoin="round"/>'
    s += f'<path d="M-62,-104H52L44,-62Q0,-50 -54,-62Z" fill="{RED}" stroke="{DARK}" stroke-width="3" stroke-linejoin="round"/><path d="M-66,-106H58" stroke="{MARI}" stroke-width="9" stroke-linecap="round"/>'
    s += "".join(f'<g transform="translate({x},-79)">{flower(12, IVORY, MARI)}</g>' for x in (-34, -4, 26))
    s += f'<circle cx="{CRANK[0]}" cy="{CRANK[1]}" r="10" fill="{SOFT}"/>' + leg("la", TEAL)
    return s + (f'<path d="M96,-116L116,-162" stroke="{IVORY}" stroke-width="25" stroke-linecap="round"/><path d="M117,-160L130,-136L148,-143" fill="none" stroke="{SKIN}" stroke-width="8" stroke-linecap="round" stroke-linejoin="round"/>'
                f'<circle cx="126" cy="-187" r="13" fill="{SKIN}"/><path d="M112,-186a14,14 0 0 1 27,-6q-13,4 -20,0q-3,5 -7,6Z" fill="{DARK}"/>')


# ---------- panels ----------
def header():
    W, H, road = 900, 366, 328
    b = f'<circle cx="738" cy="200" r="96" fill="{MARI}"/>'
    x = 500
    for i, (w, h) in enumerate(((44, 50), (34, 84), (52, 62), (30, 112), (46, 78), (38, 132), (56, 58), (40, 98), (60, 72))):
        b += f'<rect x="{x}" y="{road - h}" width="{w + 1}" height="{h}" fill="{("#1a2855", "#223264")[i % 2]}"/>'
        b += "".join(f'<rect x="{x + 9 + 13 * (j % 2)}" y="{road - h + 12 + 17 * (j // 2)}" width="5" height="7" fill="{MARI}" opacity="{(.8, .15, .15, .5, .15)[(i + j) % 5]}"/>' for j in range(2 * ((h - 30) // 17)))
        x += w
    b += f'<rect y="{road}" width="{W}" height="{H - road}" fill="{DARK}"/><path d="M0,{road}H{W}" stroke="{LINE}" stroke-width="2"/>'
    b += text(48, 56, "ফাহিম আলী রাজ", 24, MARI) + text(45, 116, "Fahim Ali Raj", 66, IVORY, 700)
    for i, role in enumerate(("Full-stack developer", "AI security researcher", "Hackathon builder")):
        b += f'<g class="role r{i}">{text(48, 156, role, 27, MARI, 700)}</g>'
    b += text(48, 190, "I build software that explains its decisions,", 20.5) + text(48, 216, "and test AI for the ways it can be tricked.", 20.5)
    b += f'<g transform="translate(0,{road + 8})"><g class="ride"><g transform="scale(.48)">{rickshaw()}</g></g></g>'
    b += "".join(f'<g transform="translate({i * 20 + 10},{H})"><circle r="9" fill="{PAINTS[i % 4]}"/><circle r="4" fill="{NAVY}"/></g>' for i in range(45))
    css = ("@keyframes role{0%{opacity:0;transform:translateY(8px)}4%,30%{opacity:1;transform:none}34%,100%{opacity:0;transform:translateY(-8px)}}.role{opacity:0;animation:role 10.5s infinite}.r1{animation-delay:3.5s}.r2{animation-delay:7s}"
           "@keyframes w{to{transform:rotate(360deg)}}.wheel{animation:w 3s linear infinite}@keyframes ride{from{transform:translateX(-130px)}to{transform:translateX(960px)}}"
           ".ride{animation:ride 30s linear infinite;animation-delay:-12s}" + leg_css("la", 0) + leg_css("lb", 180)
           + "@media (prefers-reduced-motion:reduce){*{animation:none!important}.ride{transform:translateX(400px)}.r0{opacity:1}}")
    save("header.svg", W, H, b, "Fahim Ali Raj. Full-stack developer, AI security researcher, hackathon builder. I build software that explains its decisions, and test AI for the ways it can be tricked.", css)


ICONS = {  # 48 x 48 line drawings: ivory strokes, one marigold detail
    "capzoryx": ('<path d="M4,33q20,7 40,0q-4,10 -12,10H16q-8,0 -12,-10ZM23,34V5"/>', '<path d="M27,8q14,8 11,20H27Z"/>'),
    "trajectiq": ('<path d="M24,4q10,9 8,25H16Q14,13 24,4ZM16,21l-7,9l7,1M32,21l7,9l-7,1"/>', '<path d="M20,34h8l-4,10Z"/>'),
    "agronova": ('<path d="M7,29v-7l6,-5h22l6,5v7ZM27,17V8h8"/><circle cx="13" cy="36" r="6"/><circle cx="35" cy="36" r="6"/>', '<circle cx="38" cy="8" r="4"/>'),
    "phishguard": ('<path d="M33,3v27a10,10 0 0 1 -20,0v-6M13,24l-5,7M13,24l5,7"/>', '<circle cx="33" cy="11" r="5"/>'),
    "vortex": ('<path d="M5,20v8M14,13v22M34,13v22M43,20v8"/>', '<rect x="22" y="5" width="4" height="38" rx="2"/>'),
    "queryguard": ('<path d="M24,15v18M10,33v-5h28v5"/><circle cx="10" cy="38" r="5"/><circle cx="24" cy="38" r="5"/><circle cx="38" cy="38" r="5"/>', '<circle cx="24" cy="10" r="6"/>'),
}
CARDS = [
    ("capzoryx", "Capzoryx", "I worked on Bangla voice input", ["AI finance copilot for small shops in", "Bangladesh. Warns weeks before cash", "runs short, and never moves money."], ["FastAPI", "JavaScript", "Capacitor"], 1),
    ("trajectiq", "Trajectiq", "NASA Space Apps Challenge 2026", ["Design a spacecraft, launch it, and find", "out exactly why the mission failed.", "8 destinations, 10 mission scenarios."], ["React", "Three.js", "Vite"], 1),
    ("agronova", "AgroNova", "Champion, EEE Tech Fest 2.0", ["Precision-farming rover with a live control", "room. I worked on the website, dashboard", "and the Plant Doctor AI."], ["ESP32", "MQTT", "Vite", "Gemini"], 0),
    ("queryguard", "QueryGuard", "Compiler design", ["SQL compiler front end that points to the", "exact line and column of a mistake.", "Backed by 157 regression tests."], ["C", "Flex", "Bison"], 0),
    ("phishguard", "PhishGuard", "Web security", ["Inspects a site's URL, DNS, TLS and page", "code, then explains every warning sign", "behind its risk score."], ["Python", "CustomTkinter", "Requests"], 0),
    ("vortex", "Vortex", "Real-time audio", ["Changes your voice as you speak, with ten", "presets, pitch, echo and reverb. Your", "audio never leaves the computer."], ["Java", "JavaFX", "Maven"], 0),
]


def cards():
    for slug, name, note, lines, tech, live in CARDS:
        a, d = ICONS[slug]
        b = (f'<g transform="translate(26,26)"><g fill="none" stroke="{IVORY}" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round">{a}</g><g fill="{MARI}">{d}</g></g>'
             + text(92, 49, name, 29, IVORY, 700) + text(92, 75, note, 17.5, MARI))
        if live:
            b += f'<rect x="352" y="28" width="62" height="26" rx="13" fill="{TEAL}"/><circle class="dot" cx="366" cy="41" r="4" fill="{IVORY}"/>' + text(376, 46.5, "Live", 15.5, IVORY, 700)
        else:
            b += f'<rect x="352" y="28" width="62" height="26" rx="13" fill="none" stroke="{LINE}" stroke-width="1.5"/>' + text(383, 46.5, "Code", 15.5, SOFT, 700, "middle")
        b += "".join(text(26, 116 + i * 26, t, 19.5) for i, t in enumerate(lines)) + chips(26, 192, tech, 16)
        save(f"projects/{slug}.svg", 440, 242, b, f"{name}. {note}. {' '.join(lines)} {', '.join(tech)}.", "@keyframes dot{50%{opacity:.25}}.dot{animation:dot 2s ease-in-out infinite}@media (prefers-reduced-motion:reduce){.dot{animation:none}}")


def featured():
    """ShelfMind: one wide card with a small forecast drawing."""
    b = text(32, 54, "ShelfMind AI", 33, IVORY, 700) + text(32, 82, "Featured, my own full-stack build", 18, MARI)
    x = 40 + measure("ShelfMind AI", 33, 700)
    b += f'<rect x="{x:.0f}" y="31" width="62" height="26" rx="13" fill="{TEAL}"/><circle class="dot" cx="{x + 14:.0f}" cy="44" r="4" fill="{IVORY}"/>' + text(round(x + 24), 49.5, "Live", 15.5, IVORY, 700)
    for i, t in enumerate(("Helps multi-store retailers decide what to order, how much,", "and where to move stock. It forecasts demand for every store", "and product, then sets reorder points from its own past error.")):
        b += text(32, 122 + i * 27, t, 20)
    b += chips(32, 198, ["Next.js", "TypeScript", "FastAPI", "PostgreSQL", "scikit-learn"], 17)
    past = [(620, 158), (644, 140), (668, 150), (692, 118), (716, 132), (740, 104), (764, 116)]
    b += "".join(f'<path d="M612,{y}H868" stroke="{LINE}" stroke-width="1.2"/>' for y in (60, 100, 140, 180))
    b += f'<path d="M764,116L790,84L816,92L842,58L862,50V104L842,108L816,134L790,122Z" fill="{MARI}" opacity=".2"/>'
    b += f'<path d="M{"L".join(f"{x},{y}" for x, y in past)}" fill="none" stroke="{IVORY}" stroke-width="3.5" stroke-linejoin="round" stroke-linecap="round"/>'
    b += f'<path class="next" d="M764,116L790,103L816,113L842,83L862,77" fill="none" stroke="{MARI}" stroke-width="3.5" stroke-dasharray="2 8" stroke-linejoin="round" stroke-linecap="round"/><circle cx="764" cy="116" r="6" fill="{MARI}"/>'
    b += text(620, 212, "sales so far", 16, SOFT) + text(868, 212, "forecast", 16, MARI, 500, "end")
    save("projects/shelfmind.svg", 900, 252, b, "ShelfMind AI. Helps multi-store retailers decide what to order, how much, and where to move stock. Next.js, TypeScript, FastAPI, PostgreSQL, scikit-learn.",
         "@keyframes dot{50%{opacity:.25}}.dot{animation:dot 2s ease-in-out infinite}@keyframes next{to{stroke-dashoffset:-20}}.next{animation:next 1.6s linear infinite}@media (prefers-reduced-motion:reduce){*{animation:none!important}}")


def recognition():
    items = [("Champion", "Project Showcase", "EEE Tech Fest 2.0, BUBT", "Team AgroNova, Dec 2026"),
             ("2nd Runner-Up", "AI Talent Hunt, Senior", "BUBT, solo data contest", "Dec 2026"),
             ("Paper presented", "IEEE CSDE 2026", "Prompt-injection detectors", "Cox&#8217;s Bazar, Nov 2026")]
    b = "".join(f'<path d="M{x},30V160" stroke="{LINE}" stroke-width="1.5"/>' for x in (304, 600))
    for i, (t, l1, l2, l3) in enumerate(items):
        x = 32 + i * 296
        b += text(x, 56, t, 29, MARI, 700) + text(x, 92, l1, 20.5, IVORY, 700) + text(x, 120, l2, 19) + text(x, 150, l3, 17, SOFT)
    save("recognition.svg", 900, 190, b, "Champion, Project Showcase, EEE Tech Fest 2.0, BUBT, with Team AgroNova. 2nd Runner-Up, BUBT AI Talent Hunt 2026, senior category. Paper presented at IEEE CSDE 2026, Cox&#8217;s Bazar.")


def skills():
    rows = [("Languages", ["Java", "Python", "JavaScript", "TypeScript", "C", "HTML", "CSS"]),
            ("Web, backend", ["React", "Next.js", "Three.js", "Tailwind", "FastAPI", "PostgreSQL"]),
            ("Desktop, systems", ["JavaFX", "CustomTkinter", "Maven", "Flex", "Bison"]),
            ("AI, data", ["scikit-learn", "NumPy", "Forecasting", "Calibration", "Prompt injection"]),
            ("Tools", ["Git", "GitHub Actions", "Pytest", "Vercel"])]
    b = "".join(f'<path d="M32,{76 + i * 60}H868" stroke="{LINE}" stroke-width="1.5"/>' for i in range(4))
    b += "".join(text(32, 53 + i * 60, k, 20.5, MARI, 700) + chips(212, 28 + i * 60, v, 19.5, pad=13) for i, (k, v) in enumerate(rows))
    save("skills.svg", 900, 330, b, " ".join(f"{k}: {', '.join(v)}." for k, v in rows))


def button(slug, label, w):
    save(f"{slug}.svg", w, 44, text(w / 2, 29, label, 19, IVORY, 700, "middle"), label, r=10, bg=RAISED)


if __name__ == "__main__":
    header(); featured(); cards(); recognition(); skills()
    button("linkedin", "LinkedIn", 128); button("email", "Email", 104)
    print("painted")
