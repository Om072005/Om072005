#!/usr/bin/env python3
"""
Project cards for the profile README:
  assets/adaptiverag.svg  - routing flow; a packet travels the pipeline and the router picks
                            vector, graph, or both for three example questions
  assets/raysense.svg     - wireframe rover on a turntable, laser marking a weed, project facts

Everything is drawn here, no outside files. Run once and commit the output:
  python scripts/project_cards.py
"""
import math
import sys
from html import escape
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import generate_cards as gc

OUT = Path(gc.OUT)
DIM = "#4e5058"
INK = "#dbdee1"
FACE = "#232428"


def phase_keyframes(name, on, phases, fade=0.012):
    """Opacity keyframes that are 1 during the listed phases and 0 otherwise."""
    span = 1 / phases
    stops = []
    for i in range(phases):
        a, b = i * span, (i + 1) * span
        v = 1 if i in on else 0
        stops.append((a + (fade if i else 0), v))
        stops.append((b - fade, v))
    stops = [(0, stops[0][1])] + stops + [(1, stops[-1][1])]
    body = "".join(f"{t * 100:.2f}%{{opacity:{v}}}" for t, v in stops)
    return f"@keyframes {name}{{{body}}}"


# ---------------------------------------------------------------- AdaptiveRAG
def adaptiverag_card():
    W, H, PH, SEG = 1280, 400, 3, 5.0
    LOOP = PH * SEG
    d = gc.Delays()
    MY, VY, GY = 205, 118, 292
    X = dict(question=80, classify=220, route=360, branch=520, fuse=680, generate=830, cite=975)
    out = [gc.header(24, 40, "AdaptiveRAG", "query-adaptive retrieval · vector + graph", d)]

    def fork(x0, y0, x1, y1):  # quick turn near the fork, then straight into the node
        return f"M{x0} {y0} C{x0 + 42} {y0} {x0 + 42} {y1} {x0 + 92} {y1} L{x1} {y1}"

    def join(x0, y0, x1, y1):
        return f"L{x1 - 92} {y0} C{x1 - 42} {y0} {x1 - 42} {y1} {x1} {y1}"

    head = f"M{X['question']} {MY} L{X['route']} {MY}"
    tail = f"M{X['fuse']} {MY} L{X['cite']} {MY}"
    up_in, up_out = fork(X["route"], MY, X["branch"], VY), f"M{X['branch']} {VY} " + join(X["branch"], VY, X["fuse"], MY)
    dn_in, dn_out = fork(X["route"], MY, X["branch"], GY), f"M{X['branch']} {GY} " + join(X["branch"], GY, X["fuse"], MY)

    def stroke(path, color, w=1.6, cls="", extra=""):
        c = f' class="{cls}"' if cls else ""
        return f'<path{c} d="{path}" fill="none" stroke="{color}" stroke-width="{w}" stroke-linecap="round"{extra}/>'

    # base wiring (dim), then highlighted routes per phase
    for p in (head, tail, up_in, up_out, dn_in, dn_out):
        out.append(stroke(p, DIM, 1.4))
    out.append(stroke(head, gc.ACCENT, 1.8, "flow") + stroke(tail, gc.ACCENT, 1.8, "flow"))
    out.append(f'<g class="onV">{stroke(up_in, gc.ACCENT, 1.8, "flow")}{stroke(up_out, gc.ACCENT, 1.8, "flow")}</g>')
    out.append(f'<g class="onG">{stroke(dn_in, gc.ACCENT, 1.8, "flow")}{stroke(dn_out, gc.ACCENT, 1.8, "flow")}</g>')

    nodes = [
        ("question", X["question"], MY, "question", "user input", None),
        ("classify", X["classify"], MY, "classify_query", "by question type", None),
        ("route", X["route"], MY, "route", "pick a path", None),
        ("vector", X["branch"], VY, "vector_search", "HNSW index", "onV"),
        ("graph", X["branch"], GY, "graph_search", "Neo4j · multi-hop", "onG"),
        ("fuse", X["fuse"], MY, "fuse_context", "merge + dedupe", None),
        ("generate", X["generate"], MY, "generate_answer", "LLM", None),
        ("cite", X["cite"], MY, "cite_sources", "checkable sources", None),
    ]
    for i, (_, x, y, name, sub, cls) in enumerate(nodes):
        ring = gc.ACCENT if cls is None else INK
        out.append(f'<g class="pop {d(0.1 + i * 0.08)}">'
                   f'<circle cx="{x}" cy="{y}" r="9.5" fill="{gc.PANEL}" stroke="{ring}" stroke-width="1.7"/>'
                   f'<circle cx="{x}" cy="{y}" r="3.6" fill="{ring}"/></g>')
        if cls:  # branch nodes light up when chosen
            out.append(f'<g class="{cls}"><circle cx="{x}" cy="{y}" r="17" fill="{gc.ACCENT}" opacity=".16"/>'
                       f'<circle cx="{x}" cy="{y}" r="9.5" fill="{gc.PANEL}" stroke="{gc.ACCENT}" stroke-width="1.9"/>'
                       f'<circle cx="{x}" cy="{y}" r="3.6" fill="{gc.ACCENT}"/></g>')
        out.append(f'<g class="fade {d(0.2 + i * 0.08)}">'
                   f'<text x="{x}" y="{y + 32}" fill="{gc.TEXT}" font-size="15" text-anchor="middle">{name}</text>'
                   f'<text x="{x}" y="{y + 50}" fill="{gc.MUTED}" font-size="11.5" text-anchor="middle">{sub}</text></g>')

    # packets: one per phase (two when both paths are used), moving with SMIL along the chosen route
    def full(branch_in, branch_out):
        b_in = branch_in.split("M", 1)[1].split(" ", 2)[2]  # drop the leading move-to
        b_out = branch_out.split(" ", 2)[2]
        return f"M{X['question']} {MY} L{X['route']} {MY} {b_in} {b_out} L{X['cite']} {MY}"

    routes = {0: [full(up_in, up_out)], 1: [full(dn_in, dn_out)], 2: [full(up_in, up_out), full(dn_in, dn_out)]}
    travel = 3.7
    for ph, paths in routes.items():
        a, b = ph / PH, ph / PH + travel / LOOP
        for path in paths:
            if ph == 0:
                vis = f'values="1;0" keyTimes="0;{b + 0.02:.4f}"'
            else:
                vis = f'values="0;1;0" keyTimes="0;{a:.4f};{b + 0.02:.4f}"'
            out.append(
                f'<g opacity="0"><circle r="11" fill="{gc.ACCENT}" opacity=".25"/>'
                f'<circle r="4.6" fill="#ecfeff"/>'
                f'<animateMotion dur="{LOOP}s" repeatCount="indefinite" calcMode="linear" '
                f'keyPoints="0;0;1;1" keyTimes="0;{a:.4f};{b:.4f};1" path="{path}"/>'
                f'<animate attributeName="opacity" dur="{LOOP}s" repeatCount="indefinite" calcMode="discrete" {vis}/></g>'
            )

    # example question (top) and route decision (right), switching per phase
    examples = [
        ("What does an HNSW index speed up?", "single-hop", "vector"),
        ("Which river flows through the capital of Hungary?", "multi-hop", "graph"),
        ("Which is longer, the Danube or the Rhine?", "comparison", "vector + graph"),
    ]
    px = 1062
    out.append(f'<g class="fade {d(0.5)}"><text x="600" y="30" fill="{gc.MUTED}" font-size="10.5" letter-spacing="1.5">EXAMPLE QUESTION</text>'
               f'<text x="{px}" y="{MY - 42}" fill="{gc.MUTED}" font-size="10.5" letter-spacing="1.5">ROUTE DECISION</text>'
               f'<line x1="{px - 22}" y1="{MY - 64}" x2="{px - 22}" y2="{MY + 58}" stroke="{gc.BORDER}" stroke-width="1.5" stroke-dasharray="2 3"/></g>')
    for i, (q, kind, route) in enumerate(examples):
        out.append(f'<g class="ph{i}"><text x="600" y="52" fill="{gc.TEXT}" font-size="15">“{escape(q)}”</text>'
                   f'<text x="{px}" y="{MY - 14}" fill="#b5bac1" font-size="13">type: {kind}</text>'
                   f'<text x="{px}" y="{MY + 14}" fill="{gc.ACCENT}" font-size="17" font-weight="700">→ {route}</text>'
                   f'<text x="{px}" y="{MY + 38}" fill="{gc.MUTED}" font-size="11">cost tracked per decision</text></g>')

    out.append(f'<g class="fade {d(0.9)}"><line x1="24" y1="{H - 52}" x2="{W - 24}" y2="{H - 52}" stroke="{gc.BORDER}" stroke-width="1"/>'
               f'<text x="40" y="{H - 24}" fill="{gc.MUTED}" font-size="12">Python · PyTorch · Neo4j · HNSW · LLM APIs · FastAPI</text>'
               f'<text x="{W - 40}" y="{H - 24}" fill="{gc.MUTED}" font-size="12" text-anchor="end">'
               f'my part: knowledge graphs, training, result parsing</text></g>')

    extra = (phase_keyframes("onV", {0, 2}, PH) + phase_keyframes("onG", {1, 2}, PH)
             + "".join(phase_keyframes(f"ph{i}k", {i}, PH) for i in range(PH))
             + f".onV{{animation:onV {LOOP}s infinite}}.onG{{animation:onG {LOOP}s infinite}}"
             + "".join(f".ph{i}{{animation:ph{i}k {LOOP}s infinite}}" for i in range(PH))
             + "@keyframes flow{to{stroke-dashoffset:-20}}"
             + ".flow{stroke-dasharray:6 4;animation:flow 1s linear infinite}"
             + "@media (prefers-reduced-motion:reduce){.onV,.onG,.ph1,.ph2,.flow{animation:none}.ph1,.ph2{opacity:0}}")
    # onV/onG/ph classes must also hide outside their phase when animation is off
    return gc.svg(W, H, "AdaptiveRAG: routes each question to vector search, a knowledge graph, or both",
                  "".join(out), d).replace("</style>", extra + "</style>")


# ---------------------------------------------------------------- RaySense rover
# A small hand-built model: every part is a convex solid made by extruding a 2-D outline
# along one axis. Faces are culled when they point away, parts are drawn far-to-near,
# and each face is shaded by a fixed light so the turntable reads as 3-D.
AX = {"x": (1, 0, 0), "y": (0, 1, 0), "z": (0, 0, 1)}
LIGHT = (-0.45, 0.55, 0.70)
_l = math.sqrt(sum(c * c for c in LIGHT))
LIGHT = tuple(c / _l for c in LIGHT)


def _add(*vs):
    return tuple(sum(v[k] for v in vs) for k in range(3))


def _mul(v, s):
    return tuple(c * s for c in v)


def extrude(profile, u, v, w, origin, w0, w1, *, decal0=None, decal1=None, kind="body"):
    """profile: (a, b) points along axes u, v; extruded along w from w0 to w1.
    decal0/decal1: 2-D polylines in the same (a, b) space drawn on the end caps."""
    U, V, Wv = AX[u], AX[v], AX[w]
    to3 = lambda a, b, c: _add(origin, _mul(U, a), _mul(V, b), _mul(Wv, c))
    cap0 = [to3(a, b, w0) for a, b in profile]
    cap1 = [to3(a, b, w1) for a, b in profile]
    faces = [(cap0, [[to3(a, b, w0 - 0.05 * (1 if w1 > w0 else -1)) for a, b in pl] for pl in (decal0 or [])]),
             (cap1, [[to3(a, b, w1 + 0.05 * (1 if w1 > w0 else -1)) for a, b in pl] for pl in (decal1 or [])])]
    n = len(profile)
    for i in range(n):
        j = (i + 1) % n
        faces.append(([cap0[i], cap0[j], cap1[j], cap1[i]], []))
    return {"faces": faces, "kind": kind}


def ngon(r, seg, start=0.0, cx=0.0, cy=0.0):
    return [(cx + r * math.cos(start + 2 * math.pi * k / seg), cy + r * math.sin(start + 2 * math.pi * k / seg))
            for k in range(seg)]


def chamfer_rect(w, h, c):
    x, y = w / 2, h / 2
    return [(-x + c, -y), (x - c, -y), (x, -y + c), (x, y - c), (x - c, y), (-x + c, y), (-x, y - c), (-x, -y + c)]


def hull(points):
    pts = sorted(set((round(x, 3), round(y, 3)) for x, y in points))
    cross = lambda o, a, b: (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lo, hi = [], []
    for p in pts:
        while len(lo) >= 2 and cross(lo[-2], lo[-1], p) <= 0:
            lo.pop()
        lo.append(p)
    for p in reversed(pts):
        while len(hi) >= 2 and cross(hi[-2], hi[-1], p) <= 0:
            hi.pop()
        hi.append(p)
    return lo[:-1] + hi[:-1]


def spokes(r, n, hub=1.6, cx=0.0, cy=0.0):
    lines = [[(cx + hub * math.cos(a), cy + hub * math.sin(a)), (cx + r * math.cos(a), cy + r * math.sin(a))]
             for a in (2 * math.pi * k / n + 0.3 for k in range(n))]
    ring = ngon(hub, 10, cx=cx, cy=cy)
    return lines + [ring + ring[:1]]


def rover_parts():
    """Returns groups of parts; groups are depth-sorted, parts inside a group keep this order."""
    G = []
    P = None
    # --- tracks: belt around sprocket (rear), idler (front, raised) and road wheels
    wheels = [(-26, 11, 9.0), (27, 14, 8.0)] + [(x, 6, 5.0) for x in (-13, -3, 7, 16)]
    profile = hull([pt for cx, cz, r in wheels for pt in ngon(r + 1.6, 28, cx=cx, cy=cz)])
    for side in (-1, 1):
        y_in, y_out = side * 21.0, side * 32.0
        P = []
        G.append(P)
        P.append(extrude(profile, "x", "z", "y", (0, 0, 0), y_in, y_out))
        y_face = y_out
        for i, (cx, cz, r) in enumerate(wheels):
            seg = 16 if i < 2 else 12
            rr = r - 0.6
            deco = spokes(rr * 0.82, 5 if i < 2 else 4, cx=0, cy=0)
            if i == 0:  # sprocket teeth
                teeth = []
                for k in range(12):
                    a0, a1 = 2 * math.pi * k / 12, 2 * math.pi * (k + 0.5) / 12
                    teeth += [(rr * math.cos(a0), rr * math.sin(a0)), (rr * 0.86 * math.cos(a1), rr * 0.86 * math.sin(a1))]
                deco.append(teeth + teeth[:1])
            P.append(extrude(ngon(rr, seg), "x", "z", "y", (cx, 0, cz), y_face, y_face + side * 1.8,
                             decal1=deco))
    # --- chassis with angled nose and a light bar
    P = []
    G.append(P)
    chassis = [(-31, 7), (25, 7), (34, 14), (31, 24), (-31, 24), (-34, 18)]
    vents = [[(-24 + k * 3.2, 12), (-24 + k * 3.2, 19)] for k in range(6)]
    P.append(extrude(chassis, "x", "z", "y", (0, 0, 0), -20.5, 20.5, decal0=vents, decal1=vents))
    P.append(dict(extrude(chamfer_rect(26, 3.2, 1.2), "y", "z", "x", (32.6, 0, 20.4), 0, 1.6), kind="light"))
    # --- electronics bay and battery on the chassis
    P = []
    G.append(P)
    bay = [[(-8 + k * 2.6, 26.5), (-8 + k * 2.6, 31)] for k in range(7)]
    P.append(extrude(chamfer_rect(30, 26, 2), "x", "y", "z", (-4, 0, 0), 24, 33))
    P.append(extrude([(-19, 24), (11, 24), (11, 33), (-19, 33)], "x", "z", "y", (0, 0, 0), 13.05, 13.1, decal1=bay))
    G.append([extrude(chamfer_rect(14, 10, 1.5), "x", "y", "z", (18, 0, 0), 24, 30)])
    # --- standoffs and deck
    for px in (-24, 24):
        for py in (-17, 17):
            G.append([extrude(ngon(1.7, 8), "x", "y", "z", (px, py, 0), 24, 44)])
    holes = [ngon(1.4, 8, cx=hx, cy=hy) + ngon(1.4, 8, cx=hx, cy=hy)[:1] for hx in (-24, 24) for hy in (-17, 17)]
    G.append([extrude(chamfer_rect(62, 48, 7), "x", "y", "z", (0, 0, 0), 44, 46.5, decal1=holes)])
    # --- GPS antenna at the back
    P = []
    G.append(P)
    P.append(extrude(ngon(0.8, 6), "x", "y", "z", (-24, 15, 0), 46.5, 64))
    P.append(dict(extrude(ngon(4.2, 14), "x", "y", "z", (-24, 15, 0), 64, 66.5), kind="accent"))
    # --- mast with collars
    P = []
    G.append(P)
    P.append(extrude(ngon(3.0, 14), "x", "y", "z", (-2, 0, 0), 46.5, 71))
    for z0 in (46.5, 58):
        P.append(extrude(ngon(4.6, 14), "x", "y", "z", (-2, 0, 0), z0, z0 + 3))
    # --- pan servo, tilt bracket, camera head
    G.append([extrude(chamfer_rect(12, 10, 1.5), "x", "y", "z", (-2, 0, 0), 71, 78)])
    for sy in (-6.2, 6.2):
        G.append([extrude([(-5, 78), (5, 78), (5, 84), (0, 88), (-5, 84)], "x", "z", "y", (-2, 0, 0),
                          sy - 0.6, sy + 0.6)])
    P = []
    G.append(P)
    P.append(extrude(chamfer_rect(18, 12, 2.5), "x", "z", "y", (0, 0, 88), -5.4, 5.4))
    lens_rings = [ngon(r, 16) + ngon(r, 16)[:1] for r in (2.4, 1.3)]
    P.append(dict(extrude(ngon(3.6, 16), "y", "z", "x", (9, 0, 89), 0, 4.5, decal1=lens_rings), kind="lens"))
    # --- laser emitter under the camera, with cooling fins
    P = []
    G.append(P)
    P.append(dict(extrude(ngon(2.2, 12), "y", "z", "x", (4, 0, 81.5), 0, 11), kind="laser"))
    for fx in (5.0, 6.6, 8.2):
        P.append(extrude(ngon(3.4, 12), "y", "z", "x", (fx, 0, 81.5), 0, 0.7))
    return G


LASER_TIP = (15.2, 0, 81.5)


def project(p, yaw, elev, scale, ox, oy):
    x, y, z = p
    c, s = math.cos(yaw), math.sin(yaw)
    xr, yr = x * c - y * s, x * s + y * c
    ce, se = math.cos(elev), math.sin(elev)
    return ox + xr * scale, oy + (-(z * ce) + yr * se) * scale, -(yr * ce + z * se)


def _shade(b, kind):
    lo, hi = (0x1a, 0x1b, 0x1f), (0x47, 0x4a, 0x52)
    if kind == "lens":
        lo, hi = (0x0b, 0x2a, 0x31), (0x16, 0x5e, 0x6e)
    if kind == "laser":
        lo, hi = (0x2a, 0x17, 0x1a), (0x5c, 0x2b, 0x30)
    if kind in ("light", "accent"):
        lo, hi = (0x0e, 0x4b, 0x58), (0x22, 0xb8, 0xd4)
    t = 0.18 + 0.82 * b
    return "#" + "".join(f"{round(l + (h - l) * t):02x}" for l, h in zip(lo, hi))


STROKE = {"body": "#c4c9d0", "lens": "#67e8f9", "laser": "#fca5a5", "light": "#a5f3fc", "accent": "#a5f3fc"}


def _part_svg(part, yaw, elev, scale, ox, oy, c, s, ce, se):
    verts = [p for f, _ in part["faces"] for p in f]
    centre = [sum(v[k] for v in verts) / len(verts) for k in range(3)]
    svg = []
    for f, decals in part["faces"]:
        a, b, q = f[0], f[1], f[2]
        u = [b[k] - a[k] for k in range(3)]
        w = [q[k] - a[k] for k in range(3)]
        n = [u[1] * w[2] - u[2] * w[1], u[2] * w[0] - u[0] * w[2], u[0] * w[1] - u[1] * w[0]]
        ln = math.sqrt(sum(x * x for x in n)) or 1
        n = [x / ln for x in n]
        fc = [sum(v[k] for v in f) / len(f) for k in range(3)]
        if sum(n[k] * (fc[k] - centre[k]) for k in range(3)) < 0:
            n = [-x for x in n]
        nr = (n[0] * c - n[1] * s, n[0] * s + n[1] * c, n[2])
        if nr[1] * ce + nr[2] * se <= 1e-6:  # facing away
            continue
        bright = max(0.0, sum(nr[k] * LIGHT[k] for k in range(3)))
        pts = [project(p, yaw, elev, scale, ox, oy) for p in f]
        svg.append('<path d="M' + "L".join(f"{x:.0f} {y:.0f}" for x, y, _ in pts)
                   + f'Z" fill="{_shade(bright, part["kind"])}"/>')
        for pl in decals:
            dp = [project(p, yaw, elev, scale, ox, oy) for p in pl]
            svg.append('<path class="dc" d="M' + "L".join(f"{x:.0f} {y:.0f}" for x, y, _ in dp) + '"/>')
    return f'<g stroke="{STROKE[part["kind"]]}">{"".join(svg)}</g>' if svg else ""


def rover_frame(groups, yaw, elev, scale, ox, oy):
    c, s = math.cos(yaw), math.sin(yaw)
    ce, se = math.cos(elev), math.sin(elev)
    drawn = []
    for group in groups:
        verts = [p for part in group for f, _ in part["faces"] for p in f]
        centre = [sum(v[k] for v in verts) / len(verts) for k in range(3)]
        depth = project(centre, yaw, elev, scale, ox, oy)[2]
        drawn.append((depth, "".join(_part_svg(p, yaw, elev, scale, ox, oy, c, s, ce, se) for p in group)))
    drawn.sort(key=lambda t: -t[0])  # far first
    return "".join(body for _, body in drawn)


def raysense_card(frames=40, turn=15.0):
    W, H = 1280, 470
    d = gc.Delays()
    out = [gc.header(24, 40, "RaySense", "weed-detection rover · laser elimination prototype", d)]
    vx, vy, vw, vh = 24, 64, 600, 382
    out.append(f'<defs><clipPath id="vp"><rect x="{vx}" y="{vy}" width="{vw}" height="{vh}" rx="10"/></clipPath>'
               f'<radialGradient id="spot" cx="50%" cy="58%" r="55%"><stop offset="0" stop-color="#2b2d31"/>'
               f'<stop offset="1" stop-color="#1e1f22"/></radialGradient></defs>')
    out.append(f'<rect x="{vx}" y="{vy}" width="{vw}" height="{vh}" rx="10" fill="url(#spot)" stroke="{gc.BORDER}"/>')
    out.append(f'<text x="{vx + 18}" y="{vy + 26}" fill="{gc.MUTED}" font-size="11">tracked base · pan-tilt camera · laser head</text>')

    parts = rover_parts()
    elev, scale, ox, oy = math.radians(24), 2.55, vx + vw / 2 + 4, vy + 262
    weed = (66, -4, 0)
    groups = []
    for i in range(frames):
        yaw = 2 * math.pi * i / frames + math.radians(-40)
        P = lambda p: project(p, yaw, elev, scale, ox, oy)
        # ground grid with crop rows
        g = []
        for k in range(-5, 6):
            a, b = P((k * 16, -80, 0)), P((k * 16, 80, 0))
            c1, c2 = P((-80, k * 16, 0)), P((80, k * 16, 0))
            g.append(f'M{a[0]:.0f} {a[1]:.0f}L{b[0]:.0f} {b[1]:.0f}M{c1[0]:.0f} {c1[1]:.0f}L{c2[0]:.0f} {c2[1]:.0f}')
        grid = f'<path d="{"".join(g)}" stroke="#34363c" stroke-width="1" fill="none"/>'
        sprouts = []
        for row in (-44, 44):
            for k in range(-4, 5):
                sx, sy_, _ = P((k * 16 + 4, row, 0))
                sprouts.append(f'M{sx:.0f} {sy_:.0f}l0 -5m0 2l-3 -3m3 1l3 -3')
        crops = f'<path d="{"".join(sprouts)}" stroke="#3f6f52" stroke-width="1.3" fill="none"/>'
        wx, wy, wd = P(weed)
        weed_g = (f'<path d="M{wx:.1f} {wy:.1f}l0 -11m0 4l-7 -6m7 2l6 -7m-6 2l-1 -6" stroke="#4ade80" '
                  f'stroke-width="1.7" fill="none" stroke-linecap="round"/>'
                  f'<g class="bb"><rect x="{wx - 14:.0f}" y="{wy - 24:.0f}" width="28" height="28" rx="2" fill="none" '
                  f'stroke="{gc.ACCENT}" stroke-width="1.2" stroke-dasharray="3 2"/>'
                  f'<text x="{wx - 14:.0f}" y="{wy - 28:.0f}" fill="{gc.ACCENT}" font-size="9.5">weed</text></g>')
        tx, ty, _ = P(LASER_TIP)
        beam = (f'<g class="beam"><line x1="{tx:.1f}" y1="{ty:.1f}" x2="{wx:.1f}" y2="{wy - 5:.1f}" stroke="#f87171" '
                f'stroke-width="1.6"/><circle cx="{wx:.1f}" cy="{wy - 5:.1f}" r="5" fill="#f87171" opacity=".35"/>'
                f'<circle cx="{wx:.1f}" cy="{wy - 5:.1f}" r="2.2" fill="#fee2e2"/></g>')
        body = rover_frame(parts, yaw, elev, scale, ox, oy)
        deg = (math.degrees(yaw) + 180) % 360 - 180
        hud = (f'<text x="{vx + 32}" y="{vy + vh - 22}" fill="{gc.MUTED}" font-size="12">yaw '
               f'<tspan fill="{gc.TEXT}" font-weight="700">{deg:+04.0f}°</tspan></text>')
        behind = wd > 0
        inner = (grid + crops + (weed_g + beam if behind else "")
                 + f'<g stroke-width=".9" stroke-linejoin="round">{body}</g>'
                 + ("" if behind else weed_g + beam) + hud)
        groups.append(f'<g class="fr" style="animation-delay:{(i - frames) * turn / frames:.3f}s">{inner}</g>')
    out.append(f'<g clip-path="url(#vp)">{"".join(groups)}</g>')
    out.append(f'<rect x="{vx + 16}" y="{vy + vh - 42}" width="118" height="30" rx="8" fill="none" stroke="{gc.BORDER}"/>')

    fx = 668
    facts = [
        ("What it does", "Spots weeds in crop rows and targets them with a laser instead of spraying"),
        ("Detection", "YOLOv8 + EfficientNet B0 · >60% mAP"),
        ("Goal", "Laser elimination prototype, targeting 15% less herbicide"),
        ("My part", "Computer vision pipeline for weed detection (team of 5)"),
        ("Recognition", "2nd place, PCU Ideathon 3.0"),
    ]
    y = 98
    for i, (k, v) in enumerate(facts):
        lines, line = [], ""
        for word in v.split():
            if len(line) + len(word) + 1 > 60:
                lines.append(line)
                line = word
            else:
                line = f"{line} {word}".strip()
        lines.append(line)
        t = "".join(f'<text x="{fx}" y="{y + 22 + j * 20}" fill="{gc.TEXT}" font-size="14">{escape(l)}</text>'
                    for j, l in enumerate(lines))
        out.append(f'<g class="fade {d(0.3 + i * 0.12)}"><text x="{fx}" y="{y}" fill="{gc.MUTED}" font-size="10.5" '
                   f'letter-spacing="1.5">{escape(k.upper())}</text>{t}</g>')
        y += 30 + 20 * len(lines) + 10
    cx = fx
    for i, c in enumerate(["Python", "YOLOv8", "EfficientNet B0", "OpenCV", "CUDA"]):
        w = len(c) * 7.8 + 24
        out.append(f'<g class="pop {d(1.0 + i * 0.08)}"><rect x="{cx}" y="{H - 58}" width="{w:.0f}" height="26" rx="13" '
                   f'fill="#2b2d31" stroke="{gc.BORDER}"/><text x="{cx + w / 2:.0f}" y="{H - 40.5}" fill="#67e8f9" '
                   f'font-size="12.5" text-anchor="middle">{c}</text></g>')
        cx += w + 8

    step = 100 / frames
    extra = (f"@keyframes fr{{0%,{step:.3f}%{{opacity:1}}{step + 0.001:.3f}%,100%{{opacity:0}}}}"
             f".fr{{opacity:0;animation:fr {turn}s linear infinite}}"
             ".dc{fill:none;stroke-width:.8;opacity:.85}"
             "@keyframes beam{0%,42%{opacity:0}50%,64%{opacity:1}72%,100%{opacity:0}}"
             ".beam{animation:beam 3.2s ease-in-out infinite}"
             "@keyframes bb{0%,18%{opacity:0}26%,82%{opacity:1}90%,100%{opacity:0}}"
             ".bb{animation:bb 3.2s ease-in-out infinite}"
             "@media (prefers-reduced-motion:reduce){.fr{animation:none}.fr:first-of-type{opacity:1}.beam,.bb{animation:none}}")
    return gc.svg(W, H, "RaySense weed-detection rover", "".join(out), d).replace("</style>", extra + "</style>")


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "adaptiverag.svg").write_text(adaptiverag_card(), encoding="utf-8")
    (OUT / "raysense.svg").write_text(raysense_card(), encoding="utf-8")
    print(f"Wrote adaptiverag.svg and raysense.svg to {OUT}/")
