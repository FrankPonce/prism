#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Frank Mediavilla Ponce
"""Generate PRISM's README media (static SVG, standard library only).

    python assets/make_media.py

The crystal is real geometry: a double-terminated hexagonal quartz prism, built in 3D, rotated to an
isometric three-quarter view and tilted slightly to the left, projected orthographically, depth-sorted and
lit. Back faces are drawn faintly first so the crystal reads as translucent. Output is deterministic.
House style (shared with the REI II repository): #0d1117 background, 32 px grid, Segoe UI, lavender accent.
"""
from __future__ import annotations

import math
import random
from pathlib import Path
from xml.sax.saxutils import escape

OUT = Path(__file__).resolve().parent
BG, CARD, GRID, GRIDLINE = "#0d1117", "#161b22", "#21262d", "#131922"
INK, INK2, INK3 = "#e6edf3", "#9da7b3", "#6e7781"
ACCENT, ACCENT2 = "#a5b4fc", "#7c8cf8"
FONT = "font-family=\"'Segoe UI', Inter, 'Helvetica Neue', Arial, sans-serif\""
MONO = "font-family=\"'Cascadia Code', 'SFMono-Regular', Consolas, monospace\""
SPECTRUM = ["#ff6b6b", "#ffa94d", "#ffd43b", "#69db7c", "#4dabf7", "#748ffc", "#b197fc"]

# quartz palette: deep violet core -> lavender -> ice white
DEEP, MID, LIGHT, ICE = (49, 46, 129), (124, 140, 248), (199, 210, 254), (240, 244, 255)


# ------------------------------------------------------------------------------------------------ geometry
def _rot(p, yaw, pitch, roll):
    x, y, z = p
    cy, sy = math.cos(yaw), math.sin(yaw)
    x, z = x * cy + z * sy, -x * sy + z * cy                    # yaw about the vertical axis
    cp, sp = math.cos(pitch), math.sin(pitch)
    y, z = y * cp - z * sp, y * sp + z * cp                    # pitch: tip the top toward the viewer
    cr, sr = math.cos(roll), math.sin(roll)
    x, y = x * cr - y * sr, x * sr + y * cr                    # roll: positive leans the top to the left
    return x, y, z


def _sub(a, b):
    return a[0] - b[0], a[1] - b[1], a[2] - b[2]


def _cross(a, b):
    return a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]


def _norm(v):
    n = math.sqrt(sum(c * c for c in v)) or 1.0
    return tuple(c / n for c in v)


def _dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def _mix(c1, c2, t):
    t = max(0.0, min(1.0, t))
    return "#%02x%02x%02x" % tuple(round(a + (b - a) * t) for a, b in zip(c1, c2))


def _shade(i):
    """Map light intensity 0..1 onto the quartz ramp."""
    if i < 0.35:
        return _mix(DEEP, MID, i / 0.35)
    if i < 0.75:
        return _mix(MID, LIGHT, (i - 0.35) / 0.4)
    return _mix(LIGHT, ICE, (i - 0.75) / 0.25)


def crystal_faces(r=1.0, half=1.25, top=1.15, bottom=0.75):
    """Double-terminated hexagonal prism (quartz habit): 6 side quads, 6 upper and 6 lower facets."""
    ring_hi = [(r * math.cos(math.radians(60 * k)), half, r * math.sin(math.radians(60 * k))) for k in range(6)]
    ring_lo = [(x, -half, z) for x, _, z in ring_hi]
    apex_hi, apex_lo = (0.0, half + top, 0.0), (0.0, -half - bottom, 0.0)
    faces = []
    for k in range(6):
        j = (k + 1) % 6
        faces.append(("side", [ring_lo[k], ring_lo[j], ring_hi[j], ring_hi[k]]))
        faces.append(("cap", [ring_hi[k], ring_hi[j], apex_hi]))
        faces.append(("base", [ring_lo[j], ring_lo[k], apex_lo]))
    return faces


def _hull(points):
    pts = sorted(set(points))
    if len(pts) < 3:
        return pts

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lower, upper = [], []
    for p in pts:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], p) <= 0:
            lower.pop()
        lower.append(p)
    for p in reversed(pts):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], p) <= 0:
            upper.pop()
        upper.append(p)
    return lower[:-1] + upper[:-1]


def _pts(poly):
    return " ".join(f"{x:.1f},{y:.1f}" for x, y in poly)


def crystal(cx, cy, scale, uid, yaw=math.radians(18), pitch=math.radians(-24), roll=math.radians(8),
            glow=1.0):
    """SVG group for the glowing crystal centred at (cx, cy). Returns (defs, body, silhouette points)."""
    light = _norm((-0.55, 0.75, 0.65))
    view = (0.0, 0.0, 1.0)
    faces = []
    for kind, verts in crystal_faces():
        rv = [_rot(v, yaw, pitch, roll) for v in verts]
        n = _norm(_cross(_sub(rv[1], rv[0]), _sub(rv[2], rv[0])))
        depth = sum(v[2] for v in rv) / len(rv)
        proj = [(cx + scale * v[0], cy - scale * v[1]) for v in rv]
        faces.append((kind, n, depth, proj))
    silhouette = _hull([p for _, _, _, proj in faces for p in proj])
    defs = [
        f'<filter id="glow{uid}" x="-80%" y="-80%" width="260%" height="260%"><feGaussianBlur stdDeviation="{22 * glow:.0f}"/></filter>',
        f'<filter id="soft{uid}" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="{6 * glow:.0f}"/></filter>',
        f'<radialGradient id="core{uid}" cx="50%" cy="50%" r="50%"><stop offset="0%" stop-color="#ffffff" stop-opacity="0.95"/>'
        f'<stop offset="35%" stop-color="{ACCENT}" stop-opacity="0.55"/><stop offset="100%" stop-color="{ACCENT2}" stop-opacity="0"/></radialGradient>',
        f'<linearGradient id="sheen{uid}" x1="0" y1="0" x2="1" y2="1"><stop offset="0%" stop-color="#ffffff" stop-opacity="0.55"/>'
        f'<stop offset="45%" stop-color="#ffffff" stop-opacity="0.05"/><stop offset="100%" stop-color="#ffffff" stop-opacity="0.25"/></linearGradient>',
    ]
    b = [f'<polygon points="{_pts(silhouette)}" fill="{ACCENT2}" opacity="{0.7 * glow:.2f}" filter="url(#glow{uid})"/>',
         f'<polygon points="{_pts(silhouette)}" fill="{ACCENT}" opacity="{0.35 * glow:.2f}" filter="url(#soft{uid})"/>']
    back = sorted((f for f in faces if _dot(f[1], view) <= 0), key=lambda f: f[2])
    front = sorted((f for f in faces if _dot(f[1], view) > 0), key=lambda f: f[2])
    for _, n, _, proj in back:                                    # internal structure seen through the glass
        b.append(f'<polygon points="{_pts(proj)}" fill="{_shade(0.25)}" fill-opacity="0.30" stroke="#c7d2fe" '
                 f'stroke-opacity="0.45" stroke-width="1.1" stroke-linejoin="round"/>')
    ccx = sum(p[0] for p in silhouette) / len(silhouette)
    ccy = sum(p[1] for p in silhouette) / len(silhouette)
    b.append(f'<ellipse cx="{ccx:.1f}" cy="{ccy:.1f}" rx="{scale * 0.9:.1f}" ry="{scale * 1.5:.1f}" fill="url(#core{uid})" '
             f'transform="rotate({-math.degrees(roll):.1f} {ccx:.1f} {ccy:.1f})"/>')
    for kind, n, _, proj in front:
        i = max(0.0, _dot(n, light))
        i = 0.18 + 0.82 * i + (0.08 if kind == "cap" else 0.0)
        opacity = 0.55 if kind == "side" else 0.7
        b.append(f'<polygon points="{_pts(proj)}" fill="{_shade(i)}" fill-opacity="{opacity}" stroke="#eef2ff" '
                 f'stroke-opacity="0.75" stroke-width="1.4" stroke-linejoin="round"/>')
        b.append(f'<polygon points="{_pts(proj)}" fill="url(#sheen{uid})" opacity="{0.35 + 0.4 * i:.2f}"/>')
    # a bright edge glint along the most lit vertical edge
    lit = max((f for f in front if f[0] == "side"), key=lambda f: _dot(f[1], light))
    (x1, y1), (x2, y2) = lit[3][3], lit[3][0]
    b.append(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="#ffffff" stroke-width="2.4" '
             f'stroke-linecap="round" opacity="0.9"/>')
    return defs, b, silhouette


def sparkle(x, y, r, opacity=0.9):
    s = r * 0.22
    return (f'<path d="M{x},{y - r} L{x + s},{y - s} L{x + r},{y} L{x + s},{y + s} L{x},{y + r} L{x - s},{y + s} '
            f'L{x - r},{y} L{x - s},{y - s} Z" fill="#ffffff" opacity="{opacity}"/>')


def t(x, y, s, size=16, fill=INK, weight=400, anchor="start", extra="", font=FONT):
    return (f'<text x="{x}" y="{y}" {font} font-size="{size}" font-weight="{weight}" fill="{fill}" '
            f'text-anchor="{anchor}" {extra}>{escape(s)}</text>')


def svg(w, h, defs, body, label, rx=14):
    clip = f'<clipPath id="card"><rect width="{w}" height="{h}" rx="{rx}"/></clipPath>'
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" '
            f'aria-label="{escape(label)}">\n<defs>\n' + "\n".join(defs + [clip]) + f'\n</defs>\n<rect width="{w}" '
            f'height="{h}" rx="{rx}" fill="{BG}"/>\n<g clip-path="url(#card)">\n' + "\n".join(body) + "\n</g>\n</svg>\n")


def grid(w, h, step=32):
    lines = [f'<line x1="{x}" y1="0" x2="{x}" y2="{h}" stroke="{GRIDLINE}" stroke-width="1"/>' for x in range(0, w, step)]
    lines += [f'<line x1="0" y1="{y}" x2="{w}" y2="{y}" stroke="{GRIDLINE}" stroke-width="1"/>' for y in range(0, h, step)]
    return lines


# ------------------------------------------------------------------------------------------------ banner
def banner():
    w, h = 1280, 320
    rng = random.Random(7)
    defs, body = [], grid(w, h)
    defs.append('<linearGradient id="beam" x1="0" y1="0" x2="1" y2="0"><stop offset="0%" stop-color="#ffffff" stop-opacity="0"/>'
                '<stop offset="100%" stop-color="#ffffff" stop-opacity="0.85"/></linearGradient>')
    defs.append('<linearGradient id="fade" x1="0" y1="0" x2="1" y2="0"><stop offset="0%" stop-color="#ffffff" stop-opacity="1"/>'
                '<stop offset="100%" stop-color="#ffffff" stop-opacity="0"/></linearGradient>')
    defs.append('<mask id="fadeMask"><rect x="960" y="0" width="320" height="320" fill="url(#fade)"/></mask>')
    cx, cy, sc = 980, 168, 62
    # light: a white beam enters from the left, a spectrum leaves to the right
    body.append(f'<line x1="700" y1="214" x2="{cx - 20}" y2="182" stroke="url(#beam)" stroke-width="3" stroke-linecap="round"/>')
    spread = []
    for k, col in enumerate(SPECTRUM):
        ang = math.radians(-14 + k * 6.5)
        x2, y2 = 1280, 150 + math.tan(ang) * 300
        spread.append(f'<line x1="{cx + 24}" y1="152" x2="{x2}" y2="{y2:.1f}" stroke="{col}" stroke-width="3.2" '
                      f'stroke-linecap="round" opacity="0.75"/>')
    body.append('<g mask="url(#fadeMask)">' + "".join(spread) + "</g>")
    cdefs, cbody, _ = crystal(cx, cy, sc, "B")
    defs += cdefs
    body += cbody
    for _ in range(14):
        x, y = rng.uniform(860, 1110), rng.uniform(30, 300)
        if abs(x - cx) > 70 or abs(y - cy) > 120:
            body.append(sparkle(round(x, 1), round(y, 1), rng.choice([3, 4, 5, 7]), round(rng.uniform(0.35, 0.9), 2)))
    # text
    body.append(t(72, 128, "PRISM", 84, INK, 800, extra='letter-spacing="10"'))
    body.append(t(76, 166, "Protocol for Rigorous Investigation and Scientific Methodology", 21, INK2, 500))
    body.append(f'<text x="76" y="210" {FONT} font-size="24" font-weight="700" fill="{INK}">Human-directed. '
                f'<tspan fill="{ACCENT}">AI-accelerated.</tspan> <tspan fill="#5fd4a8">Evidence-governed.</tspan></text>')
    chips = ["claims ledger", "sealed evaluation", "recursive research", "audit", "MENTOR", "GUARDIAN"]
    x = 76
    for c in chips:
        wdt = 14 + len(c) * 8.2
        body.append(f'<rect x="{x}" y="240" width="{wdt:.0f}" height="28" rx="14" fill="{CARD}" stroke="{GRID}"/>')
        body.append(t(x + wdt / 2, 259, c, 14, INK2, 500, "middle", font=MONO))
        x += wdt + 10
    return svg(w, h, defs, body, "PRISM: Protocol for Rigorous Investigation and Scientific Methodology. "
               "Human-directed. AI-accelerated. Evidence-governed. A glowing quartz prism splits a beam of light.")


# ------------------------------------------------------------------------------------------------ logo
def logo():
    w = h = 512
    rng = random.Random(3)
    defs, body = [], grid(w, h)
    cdefs, cbody, _ = crystal(256, 268, 92, "L", glow=1.25)
    defs += cdefs
    body += cbody
    for x, y, r, o in [(96, 120, 6, 0.8), (418, 96, 4, 0.6), (432, 360, 7, 0.85), (82, 392, 4, 0.55),
                       (372, 452, 3, 0.5), (140, 470, 5, 0.6), (300, 56, 3, 0.45)]:
        body.append(sparkle(x, y, r, o))
    return svg(w, h, defs, body, "PRISM logo: a glowing double-terminated quartz prism.", rx=96)


# ------------------------------------------------------------------------------------------------ research cycle
def cycle():
    w, h = 1280, 640
    defs = []
    body = grid(w, h)
    cx, cy, R = 640, 352, 200
    steps = [("Plan", "question, hypotheses, baselines, preregister", "prism-plan"),
             ("Run", "freeze, smoke-test, guarded execution", "prism-guardian"),
             ("Analyse", "results file, intervals, claim ledger", "prism-analysis"),
             ("Audit", "blind first look, adversarial checks", "prism-audit"),
             ("Reassess", "seven questions, gap registry", "prism-recursive"),
             ("Decide", "continue · redirect · terminate · escalate", "gaps-next")]
    pos = []
    for k in range(len(steps)):
        a = math.radians(-90 + k * 60)
        pos.append((cx + R * 1.62 * math.cos(a), cy + R * math.sin(a)))
    rx, ry = R * 1.62, R
    body.append(f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" fill="none" stroke="{INK3}" stroke-width="2" '
                f'stroke-dasharray="2 7" stroke-linecap="round"/>')
    for k in range(len(steps)):                                   # clockwise arrowheads between the boxes
        a = math.radians(-90 + k * 60 + 30)
        x, y = cx + rx * math.cos(a), cy + ry * math.sin(a)
        tx, ty = -rx * math.sin(a), ry * math.cos(a)               # tangent (clockwise in screen coordinates)
        ang = math.degrees(math.atan2(ty, tx))
        body.append(f'<path d="M-9,-7 L9,0 L-9,7 z" fill="{ACCENT}" transform="translate({x:.1f} {y:.1f}) rotate({ang:.1f})"/>')
    for (name, desc, tag), (x, y) in zip(steps, pos):
        body.append(f'<rect x="{x - 150:.1f}" y="{y - 40:.1f}" width="300" height="80" rx="16" fill="{CARD}" stroke="{GRID}"/>')
        body.append(t(x, y - 10, name, 21, INK, 700, "middle"))
        body.append(t(x, y + 12, desc, 13, INK2, 400, "middle"))
        body.append(t(x, y + 30, tag, 12, ACCENT, 500, "middle", font=MONO))
    cdefs, cbody, _ = crystal(cx, cy + 8, 30, "C", glow=0.7)
    defs += cdefs
    body += cbody
    body.append(t(cx, cy + 96, "Human research director", 15, INK, 700, "middle"))
    body.append(t(cx, cy + 116, "approves spend, strategy, publication", 13, INK2, 400, "middle"))
    body.append(t(40, 44, "Bounded recursive research", 24, INK, 700))
    body.append(t(40, 70, "Every cycle is audited, budgeted and allowed to end. Reviewer approval is diagnostic, never the goal.",
                  15, INK2))
    body.append(t(40, h - 24, "Guard-rails: iteration and cost budgets · stall detection · duplicate-investigation check · "
                  "no tuning on sealed sets · human gates for strategic change", 13, INK3))
    return svg(w, h, defs, body, "The PRISM research cycle: plan, run, analyse, audit, reassess, decide, around a human "
               "research director.")


# ------------------------------------------------------------------------------------------------ evidence levels
def evidence():
    w, h = 1280, 320
    levels = [("anecdotal", "a single observation", "#6e7781"),
              ("exploratory", "pilot, labelled as such", "#8b949e"),
              ("development", "data the implementer wrote or tuned on", "#a5b4fc"),
              ("held-out", "one frozen run, aggregates only", "#7c8cf8"),
              ("sealed", "custodian-held, never seen by implementers", "#5fd4a8"),
              ("independent replication", "new data, different author or model family", "#3fb950")]
    body = grid(w, h)
    body.append(t(40, 44, "Evidence levels: every claim in the ledger carries one", 24, INK, 700))
    body.append(t(40, 70, "A claim cannot be labelled confirmatory below held-out (ledger-check: OVERCLAIM_LEVEL).", 15, INK2))
    x0, base, step_w, step_h = 40, 296, 200, 26
    for k, (name, desc, col) in enumerate(levels):
        x = x0 + k * (step_w + 4)
        top = base - 64 - k * step_h
        body.append(f'<rect x="{x}" y="{top}" width="{step_w}" height="{base - top}" rx="10" fill="{CARD}" stroke="{GRID}"/>')
        body.append(f'<rect x="{x}" y="{top}" width="{step_w}" height="6" rx="3" fill="{col}"/>')
        body.append(t(x + 14, top + 32, name, 16, col, 700))
        words, line, ly = desc.split(), "", top + 54
        for wd in words:
            if len(line) + len(wd) > 24:
                body.append(t(x + 14, ly, line.strip(), 13, INK2))
                line, ly = "", ly + 18
            line += wd + " "
        body.append(t(x + 14, ly, line.strip(), 13, INK2))
    return svg(w, h, [], body, "PRISM evidence levels from anecdotal to independent replication.")


def main():
    files = {"banner.svg": banner(), "logo.svg": logo(), "research-cycle.svg": cycle(),
             "evidence-levels.svg": evidence()}
    for name, text in files.items():
        (OUT / name).write_text(text, encoding="utf-8", newline="\n")
        print(f"wrote assets/{name} ({len(text):,} bytes)")


if __name__ == "__main__":
    main()
