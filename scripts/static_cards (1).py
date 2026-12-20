#!/usr/bin/env python3
"""
Build the cards that don't need GitHub data:
  assets/header.svg       - name typed out, with a floating moon that slowly changes phase
  assets/btn-*.svg        - LinkedIn, email and portfolio buttons
  assets/techstack.svg    - icons on tiles that pop in, then a cyan scan sweeps across
  assets/recognition.svg  - achievements over a faint square grid with twinkling cyan squares

Icons come from devicon (MIT), recoloured to one colour and inlined, because an SVG
shown as <img> on GitHub can't load other images. Run once; commit the output.

  python scripts/static_cards.py path/to/devicon/icons
"""
import random
import re
import sys
import xml.etree.ElementTree as ET
from html import escape
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import generate_cards as gc  # shared palette, header, delays, base animation

OUT = Path(gc.OUT)
TILE = "#2b2d31"
ICON = "#dbdee1"
SVG_NS = "http://www.w3.org/2000/svg"
ET.register_namespace("", SVG_NS)

STACK = {
    "ML & CV": [("pandas", "pandas"), ("numpy", "NumPy"), ("scikitlearn", "scikit-learn"),
                ("tensorflow", "TensorFlow"), ("opencv", "OpenCV")],
    "DevOps & Cloud": [("git", "Git"), ("github", "GitHub"), ("docker", "Docker"),
                       ("googlecloud", "Google Cloud"), ("kubernetes", "Kubernetes")],
    "Languages": [("python", "Python"), ("java", "Java")],
    "Backend": [("fastapi", "FastAPI"), ("flask", "Flask")],
    "Tools": [("vscode", "VS Code"), ("jupyter", "Jupyter"), ("anaconda", "Anaconda"), ("kaggle", "Kaggle")],
}

RECOGNITION = [
    ("26th of 32,000+", "Amazon ML Challenge", "Ranked 26th out of 32,000+ teams", "2026", "top"),
    ("Regional Finalist", "eYantra Innovation Challenge (eYIC)", "IIT Bombay", "2025–26", "final"),
    ("2nd Place", "PCU Ideathon 3.0", "RaySense, innovation in precision agriculture", "2026", "second"),
    ("2nd Place", "CodersinPune", "by HackWithPune", "2026", "second"),
    ("2nd Place", "Prakalp National Level Project Expo", "JSPM RSCOE", "2026", "second"),
    ("3rd Place", "BizQuest", "PCU BizNest", "", "third"),
    ("College-Level Finalist", "Smart India Hackathon (Internal Round)", "PCU", "2025, 2026", "final"),
]
BADGE = {  # fill, text colour, outline
    "top": ("#a5f3fc", "#0b2a30", None),
    "second": ("#06b6d4", "#062126", None),
    "third": ("#0e7490", "#ecfeff", None),
    "final": ("none", "#67e8f9", "#06b6d4"),
}


# ---------------------------------------------------------------- icons
def _is_white(v):
    return v and v.strip().lower() in ("#fff", "#ffffff", "white")


def load_icon(icons_dir, name, uid):
    folder = Path(icons_dir) / name
    for variant in ("plain", "original"):
        f = folder / f"{name}-{variant}.svg"
        if f.exists():
            break
    root = ET.parse(f).getroot()
    vb = root.get("viewBox", "0 0 128 128")
    for el in root.iter():
        tag = el.tag.split("}")[-1]
        style = el.attrib.pop("style", "")
        fill = el.attrib.pop("fill", None)
        m = re.search(r"fill:\s*([^;]+)", style)
        fill = fill or (m.group(1) if m else None)
        el.attrib.pop("class", None)
        el.attrib.pop("opacity", None)
        el.attrib.pop("fill-opacity", None)
        if tag in ("path", "circle", "ellipse", "rect", "polygon", "polyline"):
            if fill == "none":
                el.set("fill", "none")
            elif _is_white(fill):
                el.set("fill", TILE)  # white cut-outs become tile-coloured holes
        if "id" in el.attrib:
            el.set("id", f"{uid}-{el.get('id')}")
    inner = "".join(ET.tostring(c, encoding="unicode") for c in root
                    if c.tag.split("}")[-1] not in ("defs", "title", "style"))
    inner = re.sub(r'url\(#([^)]+)\)', rf'url(#{uid}-\1)', inner)
    inner = inner.replace(f' xmlns="{SVG_NS}"', "")
    return vb, inner


# ---------------------------------------------------------------- tech stack
def techstack_card(icons_dir):
    W, H = 1280, 408
    d = gc.Delays()
    tw, th, gap = 98, 100, 12
    pitch = tw + gap
    out = [gc.header(24, 40, "Tech stack", "what I build with", d)]

    # where each group sits: (group, x, y)
    row1, row2 = 92, 92 + 160
    places = [("ML & CV", 48, row1), ("DevOps & Cloud", 676, row1),
              ("Languages", 48, row2), ("Backend", 48 + 2 * pitch + 46, row2), ("Tools", 676, row2)]
    n = 0
    for group, gx, gy in places:
        out.append(f'<g class="fade {d(0.1 + n * 0.05)}"><rect x="{gx}" y="{gy - 13}" width="3" height="14" '
                   f'rx="1.5" fill="{gc.ACCENT}"/><text x="{gx + 10}" y="{gy}" fill="{gc.MUTED}" '
                   f'font-size="11" letter-spacing="1">{escape(group.upper())}</text></g>')
        for k, (slug, label) in enumerate(STACK[group]):
            x, y = gx + k * pitch, gy + 14
            vb, inner = load_icon(icons_dir, slug, f"i{n}")
            scan_at = 0.0 + (x / W) * 1.1  # left-to-right sweep
            out.append(
                f'<g class="pop {d(0.2 + n * 0.06)}">'
                f'<rect x="{x}" y="{y}" width="{tw}" height="{th}" rx="10" fill="{TILE}" stroke="{gc.BORDER}"/>'
                f'<g class="tint {d(scan_at)}" fill="{ICON}">'
                f'<svg x="{x + tw / 2 - 22}" y="{y + 16}" width="44" height="44" viewBox="{vb}">{inner}</svg></g>'
                f'<text x="{x + tw / 2}" y="{y + 84}" fill="{gc.MUTED}" font-size="10.5" '
                f'text-anchor="middle">{escape(label)}</text>'
                f'<rect class="scan {d(scan_at)}" x="{x}" y="{y}" width="{tw}" height="{th}" rx="10" '
                f'fill="none" stroke="{gc.ACCENT}" stroke-width="1.6"/>'
                f'</g>'
            )
            n += 1
    L = gc.LOOP
    p = lambda s: f"{s / L * 100:.2f}%"
    extra = (
        # two cyan sweeps per loop: outline flashes and the icon turns cyan
        f"@keyframes scan{{0%,{p(2.6)}{{opacity:0}}{p(2.9)}{{opacity:1}}{p(3.5)},{p(5.6)}{{opacity:0}}"
        f"{p(5.9)}{{opacity:1}}{p(6.5)},100%{{opacity:0}}}}"
        f"@keyframes tint{{0%,{p(2.6)}{{fill:{ICON}}}{p(2.9)}{{fill:{gc.ACCENT}}}{p(3.6)},{p(5.6)}{{fill:{ICON}}}"
        f"{p(5.9)}{{fill:{gc.ACCENT}}}{p(6.6)},100%{{fill:{ICON}}}}}"
        f".scan,.tint{{animation-duration:{L}s;animation-iteration-count:infinite;animation-timing-function:ease-out}}"
        ".scan{animation-name:scan;opacity:0}.tint{animation-name:tint}"
        "@media (prefers-reduced-motion:reduce){.scan,.tint{animation:none}}"
    )
    return gc.svg(W, H, "Tech stack", "".join(out), d).replace("</style>", extra + "</style>")


# ---------------------------------------------------------------- recognition
def recognition_card():
    W, H = 1280, 640
    d = gc.Delays()
    rnd = random.Random(42)
    out = []
    # background: faint square grid fading out toward the centre, with a few twinkling cyan squares
    out.append('<defs><radialGradient id="rg" cx="50%" cy="55%" r="75%">'
               '<stop offset="0" stop-color="#000"/><stop offset=".55" stop-color="#555"/>'
               '<stop offset="1" stop-color="#fff"/></radialGradient>'
               f'<mask id="rm"><rect width="{W}" height="{H}" fill="url(#rg)"/></mask>'
               f'<clipPath id="rc"><rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="10"/></clipPath></defs>')
    grid, tw = [], []
    for gy in range(8, H, 20):
        for gx in range(8, W, 20):
            grid.append(f'<rect x="{gx}" y="{gy}" width="12" height="12" rx="2"/>')
            if rnd.random() < 0.02:
                tw.append((gx, gy, rnd.uniform(0, 6), rnd.choice(gc.LEVELS[1:])))
    out.append(f'<g clip-path="url(#rc)"><g mask="url(#rm)" fill="#36383e">{"".join(grid)}</g>')
    out.append('<g mask="url(#rm)">' + "".join(
        f'<rect class="tw" style="animation-delay:{dl:.2f}s" x="{x}" y="{y}" width="12" height="12" rx="2" fill="{c}"/>'
        for x, y, dl, c in tw) + "</g></g>")

    out.append(gc.header(24, 40, "Recognition", "hackathons, challenges & expos", d))
    rx, rw, rh, y0 = 40, W - 80, 66, 78
    for i, (rank, title, detail, year, kind) in enumerate(RECOGNITION):
        y = y0 + i * (rh + 10)
        fill, tcol, stroke = BADGE[kind]
        st = f' stroke="{stroke}" stroke-width="1.3"' if stroke else ""
        out.append(
            f'<g class="fade {d(0.25 + i * 0.12)}">'
            f'<rect x="{rx}" y="{y}" width="{rw}" height="{rh}" rx="9" fill="{TILE}" stroke="{gc.BORDER}"/>'
            f'<text x="{rx + 250}" y="{y + 29}" fill="{gc.TEXT}" font-size="19" font-weight="700">{escape(title)}</text>'
            f'<text x="{rx + 250}" y="{y + 52}" fill="#b5bac1" font-size="15">{escape(detail)}</text>'
            f'<text x="{rx + rw - 22}" y="{y + 40}" fill="#b5bac1" font-size="15" text-anchor="end">{escape(year)}</text>'
            f'</g>'
            f'<g class="pop {d(0.4 + i * 0.12)}">'
            f'<rect x="{rx + 16}" y="{y + 17}" width="214" height="32" rx="16" fill="{fill}"{st}/>'
            f'<text x="{rx + 123}" y="{y + 38}" fill="{tcol}" font-size="14" font-weight="700" '
            f'text-anchor="middle">{escape(rank)}</text></g>'
        )
    extra = ("@keyframes tw{0%,100%{opacity:0}35%{opacity:.9}70%{opacity:0}}"
             ".tw{opacity:0;animation:tw 6s ease-in-out infinite}"
             "@media (prefers-reduced-motion:reduce){.tw{animation:none}}")
    return gc.svg(W, H, "Recognition", "".join(out), d).replace("</style>", extra + "</style>")


# ---------------------------------------------------------------- header
NAME = "Om Manish Vibhute"
INTRO = ["Computer Science undergraduate (AI & ML) · Pune, India", "Building around AI & ML."]


def header_card():
    W, H = 1280, 300
    d = gc.Delays()
    rnd = random.Random(3)
    out = []
    # stars, mostly toward the moon side
    stars = []
    for _ in range(46):
        x, y = rnd.uniform(560, W - 20), rnd.uniform(18, H - 18)
        r, dl = rnd.choice([0.8, 1, 1.2, 1.6]), rnd.uniform(0, 6)
        stars.append(f'<circle class="tw" style="animation-delay:{dl:.2f}s" cx="{x:.0f}" cy="{y:.0f}" r="{r}" fill="#e6f6f8"/>')
    out.append(f'<g>{"".join(stars)}</g>')

    # moon: halo pulse, gentle float, shadow sliding so the phase slowly changes
    cx, cy, R = 1140, 104, 46
    out.append(
        '<defs><radialGradient id="halo"><stop offset="0" stop-color="#67e8f9" stop-opacity=".32"/>'
        '<stop offset=".45" stop-color="#22d3ee" stop-opacity=".10"/><stop offset="1" stop-color="#22d3ee" stop-opacity="0"/>'
        f'</radialGradient><clipPath id="disk"><circle cx="{cx}" cy="{cy}" r="{R}"/></clipPath></defs>'
        f'<g class="float"><circle class="halo" cx="{cx}" cy="{cy}" r="{R * 2.3}" fill="url(#halo)"/>'
        f'<circle cx="{cx}" cy="{cy}" r="{R}" fill="#e3f4f6"/>'
        f'<g fill="#c9e2e6"><circle cx="{cx - 16}" cy="{cy - 12}" r="9"/><circle cx="{cx + 6}" cy="{cy + 18}" r="6"/>'
        f'<circle cx="{cx - 20}" cy="{cy + 16}" r="4.5"/><circle cx="{cx + 14}" cy="{cy - 22}" r="3.5"/>'
        f'<circle cx="{cx - 2}" cy="{cy - 2}" r="3"/></g>'
        f'<g clip-path="url(#disk)"><circle class="phase" cx="{cx + 30}" cy="{cy - 8}" r="{R + 2}" fill="#2a2c31"/></g>'
        f'</g>'
    )

    out.append(f'<text class="fade {d(0.1)}" x="64" y="92" fill="{gc.MUTED}" font-size="17">Hey! I\'m</text>')
    name_w = len(NAME) * 27.7
    out.append(f'<text x="64" y="146" fill="{gc.TEXT}" font-size="46" font-weight="700">{NAME}</text>')
    out.append(f'<rect class="cover" x="60" y="100" width="{name_w + 12:.0f}" height="60" fill="{gc.PANEL}"/>')
    out.append(f'<rect class="cursor" x="66" y="108" width="4" height="44" rx="1" fill="{gc.ACCENT}"/>')
    for i, line in enumerate(INTRO):
        color, size = (gc.TEXT, 16) if i == 0 else (gc.MUTED, 15)
        out.append(f'<text class="fade {d(1.9 + i * 0.25)}" x="64" y="{196 + i * 30}" fill="{color}" '
                   f'font-size="{size}">{escape(line)}</text>')
    # little contribution-square strip, light to dark cyan
    for k in range(28):
        lvl = 1 + min(3, k * 4 // 28)
        out.append(f'<rect class="pop {d(2.3 + k * 0.035)}" x="{64 + k * 15}" y="252" width="11" height="11" '
                   f'rx="2" fill="{gc.LEVELS[lvl]}"/>')

    steps = len(NAME)
    extra = (
        f"@keyframes type{{from{{transform:scaleX(1)}}to{{transform:scaleX(0)}}}}"
        f"@keyframes caret{{from{{transform:translateX(0)}}to{{transform:translateX({name_w:.0f}px)}}}}"
        "@keyframes blink{0%,50%{opacity:1}50.01%,100%{opacity:0}}"
        f".cover{{transform-box:fill-box;transform-origin:right;animation:type 1.5s steps({steps}) .4s both}}"
        f".cursor{{animation:caret 1.5s steps({steps}) .4s both,blink 1s 1.9s infinite}}"
        "@keyframes tw{0%,100%{opacity:.15}35%{opacity:1}70%{opacity:.15}}"
        ".tw{opacity:.15;animation:tw 6s ease-in-out infinite}"
        "@keyframes halo{0%,100%{transform:scale(.92);opacity:.8}50%{transform:scale(1.06);opacity:1}}"
        ".halo{transform-box:fill-box;transform-origin:center;animation:halo 5s ease-in-out infinite}"
        "@keyframes float{0%,100%{transform:translateY(-5px)}50%{transform:translateY(5px)}}"
        ".float{animation:float 7s ease-in-out infinite}"
        "@keyframes phase{0%,100%{transform:translateX(0)}50%{transform:translateX(26px)}}"
        ".phase{animation:phase 14s ease-in-out infinite}"
        "@media (prefers-reduced-motion:reduce){.cover{animation:none;opacity:0}.cursor,.tw,.halo,.float,.phase{animation:none}}"
    )
    return gc.svg(W, H, f"{NAME}, AI & ML", "".join(out), d).replace("</style>", extra + "</style>")


def button(icons_dir, kind):
    W, H = 190, 46
    if kind == "linkedin":
        vb, inner = load_icon(icons_dir, "linkedin", "li")
        icon = f'<g fill="{gc.ACCENT}"><svg x="18" y="12" width="22" height="22" viewBox="{vb}">{inner}</svg></g>'
        label = "LinkedIn"
    elif kind == "portfolio":
        icon = (f'<g fill="none" stroke="{gc.ACCENT}" stroke-width="1.8">'
                f'<circle cx="30" cy="23" r="11"/><ellipse cx="30" cy="23" rx="4.6" ry="11"/>'
                f'<path d="M19.5 19.5h21M19.5 26.5h21"/></g>')
        label = "Portfolio"
    else:
        icon = (f'<g fill="none" stroke="{gc.ACCENT}" stroke-width="2" stroke-linejoin="round">'
                f'<rect x="18" y="14" width="24" height="18" rx="3"/><path d="M19 16 30 25 41 16"/></g>')
        label = "Email me"
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
            f'role="img" aria-label="{label}"><title>{label}</title>'
            f'<rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" rx="23" fill="{gc.PANEL}" stroke="{gc.BORDER}"/>'
            f'{icon}<text x="56" y="28.5" fill="{gc.TEXT}" font-size="14" font-weight="600" '
            f'font-family="{gc.FONT}">{label}</text></svg>')


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "header.svg").write_text(header_card(), encoding="utf-8")
    (OUT / "btn-linkedin.svg").write_text(button(sys.argv[1], "linkedin"), encoding="utf-8")
    (OUT / "btn-email.svg").write_text(button(sys.argv[1], "email"), encoding="utf-8")
    (OUT / "btn-portfolio.svg").write_text(button(sys.argv[1], "portfolio"), encoding="utf-8")
    (OUT / "techstack.svg").write_text(techstack_card(sys.argv[1]), encoding="utf-8")
    (OUT / "recognition.svg").write_text(recognition_card(), encoding="utf-8")
    print(f"Wrote header, buttons, techstack and recognition SVGs to {OUT}/")
