#!/usr/bin/env python3
"""Inline SVG figures and animations of the deck.

Run from the deck folder:  python3 art/figures.py
It rewrites, in index.html, whatever sits between the markers
    <!-- svg:NAME -->  ...  <!-- /svg:NAME -->
Edit the data here and rerun; do not edit those SVG blocks by hand.

An animation is a list of frames. Each frame is a <g class="token">: Flides
shows them one at a time (Space), each one replacing the previous. The static
part of a figure is drawn outside the frames.
"""
import re
from fractions import Fraction as Fr
from pathlib import Path

DECK = Path(__file__).resolve().parent.parent

# --------------------------------------------------------------------------
# primitives
# --------------------------------------------------------------------------

def T(x, y, s, c=""):
    return f'<text x="{x:.1f}" y="{y:.1f}" class="{c}">{s}</text>'

def L(x1, y1, x2, y2, c="ax"):
    return f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" class="{c}"/>'

def A(x1, y1, x2, y2, col="ink", c="w2"):
    """arrow"""
    return (f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" '
            f'class="s-{col} {c}" marker-end="url(#ah-{col})"/>')

def P(d, col="ink", c="w2", arrow=True):
    m = f' marker-end="url(#ah-{col})"' if arrow else ""
    return f'<path d="{d}" class="s-{col} f-none {c}"{m}/>'

def R(x, y, w, h, c="", rx=0):
    return f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx}" class="{c}"/>'

def C(x, y, r, c=""):
    return f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r:.1f}" class="{c}"/>'

def diamond(x, y, r, c="f-gold"):
    return f'<path d="M{x:.1f},{y-r:.1f} L{x+r:.1f},{y:.1f} L{x:.1f},{y+r:.1f} L{x-r:.1f},{y:.1f} Z" class="{c}"/>'

def poly(points, c=""):
    pts = " ".join(f"{x:.1f},{y:.1f}" for x, y in points)
    return f'<polyline points="{pts}" class="{c}"/>'

def figure(W, H, base, frames=()):
    n = len(frames)
    out = [f'<svg class="fig" width="{W}" height="{H}" viewBox="0 0 {W} {H}">', base]
    for k, body in enumerate(frames, 1):
        out.append(f'<g class="token">{body}{T(W - 2, 12, f"{k} / {n}", "fc")}</g>')
    out.append('</svg>')
    return "\n".join(out)

def num(v):
    """pretty number with a real minus sign"""
    if isinstance(v, float) and v.is_integer():
        v = int(v)
    s = str(v)
    return s.replace("-", "\u2212")

MINUS = "\u2212"

# --------------------------------------------------------------------------
# I. price search
# --------------------------------------------------------------------------

def numberline(x0, x1, y, lo, hi, labels, ticks=None):
    X = lambda v: x0 + (v - lo) / (hi - lo) * (x1 - x0)
    s = [L(x0 - 14, y, x1 + 14, y)]
    for v in (ticks if ticks is not None else range(lo, hi + 1)):
        s.append(L(X(v), y - 4, X(v), y + 4))
    for v in labels:
        s.append(L(X(v), y - 7, X(v), y + 7))
        s.append(T(X(v), y + 25, num(v), "mid t-muted"))
    return X, "".join(s)

def fig_bisection():
    W, H, y = 800, 185, 92
    X, base = numberline(60, 740, y, -8, 8, [-8, -4, 0, 4, 8])
    v = 3
    base += diamond(X(v), y - 34, 7) + L(X(v), y - 27, X(v), y - 8, "s-gold dash")
    base += T(X(v), y - 48, "hidden v", "mid t-gold it")

    def band(a, b):
        return R(X(a) - 6, y - 9, X(b) - X(a) + 12, 18, "f-even soft2", 9)

    def query(p, sign):
        s = f'<path d="M{X(p):.1f},{y+34:.1f} l-8,14 l16,0 Z" class="f-ink"/>'
        s += T(X(p), y + 68, f"query p = {num(p)}", "mid b")
        if sign > 0:
            s += A(X(p) + 16, y + 42, X(p) + 76, y + 42, "green", "w3") + T(X(p) + 92, y + 48, "+", "mid t-green b big")
        else:
            s += A(X(p) - 16, y + 42, X(p) - 76, y + 42, "odd", "w3") + T(X(p) - 92, y + 48, MINUS, "mid t-odd b big")
        return s

    cap = lambda s: T(60, 178, s, "t-muted")
    frames = [
        band(-8, 8) + cap("v is one of the 17 integers of [\u22128, 8]"),
        band(-8, 8) + query(0, +1) + cap("answer +: v is above 0"),
        band(1, 8) + query(4, -1) + cap("answer \u2212: v is below 4"),
        band(1, 3) + query(2, +1) + cap("answer +: v is above 2"),
        band(3, 3) + T(X(3), y + 68, "v = 3", "mid b t-green big") + cap("found after 3 queries: about log\u2082(2R) in general"),
    ]
    return figure(W, H, base, frames)

def fig_slots():
    W, H, y = 800, 178, 96
    X, base = numberline(60, 740, y, -8, 8, [-8, -4, 0, 4, 8])
    base += T(752, y - 12, "p\u1d62", "it big")
    band = lambda a, b, col: R(X(a), y - 10, X(b) - X(a), 20, f"f-{col} soft2")
    brk = lambda v, col: L(X(v), y - 16, X(v), y + 16, f"s-{col} w3")
    dot = lambda v: C(X(v), y, 6.5, "f-ink") + T(X(v), y + 48, f"p\u1d62 = {num(v)}", "mid b")
    top = lambda s, c="": T(400, 22, s, "mid b " + c)
    cap = lambda s, c="t-muted": T(400, 172, s, "mid " + c)
    frames = [
        band(2, 8.3, "green") + brk(2, "green") + top("slot (i, +1) with demand 2:   p\u1d62 \u2265 2", "t-green"),
        band(2, 8.3, "green") + brk(2, "green") + dot(-1)
        + A(X(-1), y - 26, X(2) - 3, y - 26, "odd", "w3") + T(X(0.5), y - 36, "surplus 3", "mid t-odd b")
        + top("slot (i, +1) with demand 2:   p\u1d62 \u2265 2", "t-green")
        + cap("surplus = demand \u2212 signed price = 2 \u2212 (\u22121) = 3 > 0: not met", "t-odd"),
        band(-8.3, 5, "even") + brk(5, "even")
        + top("slot (i, \u22121) with demand \u22125:   \u2212p\u1d62 \u2265 \u22125,  that is  p\u1d62 \u2264 5", "t-even"),
        band(2, 5, "green") + brk(2, "green") + brk(5, "even") + dot(7)
        + A(X(7), y - 26, X(5) + 3, y - 26, "odd", "w3") + T(X(6), y - 36, "surplus 2", "mid t-odd b")
        + top("both slots:   2 \u2264 p\u1d62 \u2264 5")
        + cap("(i, \u22121): surplus \u22125 + 7 = 2 > 0, not met.    (i, +1): surplus 2 \u2212 7 = \u22125, met.", "t-odd"),
        band(2, 5, "green") + brk(2, "green") + brk(5, "even") + dot(3)
        + top("both slots:   2 \u2264 p\u1d62 \u2264 5")
        + cap("surpluses \u22121 and \u22122: both \u2264 0, all demands are met", "t-green"),
    ]
    return figure(W, H, base, frames)

# the 2D hypothesis used on three slides: 1 <= p1 <= 4, -1 <= p2 <= 2
DEM = {(1, +1): 1, (1, -1): -4, (2, +1): -1, (2, -1): -2}
SLOTNAME = {(1, +1): "(1, +1)", (1, -1): "(1, \u22121)", (2, +1): "(2, +1)", (2, -1): "(2, \u22121)"}

def plane():
    X = lambda v: 290 + v * 30
    Y = lambda v: 160 - v * 24
    s = L(X(-8.6), Y(0), X(8.6), Y(0)) + L(X(0), Y(-6.3), X(0), Y(6.3))
    for v in range(-8, 9):
        if v:
            s += L(X(v), Y(0) - 3, X(v), Y(0) + 3)
    for v in range(-6, 7):
        if v:
            s += L(X(0) - 3, Y(v), X(0) + 3, Y(v))
    s += T(X(8.6) + 6, Y(0) + 5, "p\u2081", "it big") + T(X(0) - 10, Y(6.3) + 12, "p\u2082", "it big end")
    s += R(X(1), Y(2), X(4) - X(1), Y(-1) - Y(2), "f-gold soft2 s-gold w2", 3)
    return X, Y, s

def surpluses(p):
    return {s: DEM[s] - s[1] * p[s[0] - 1] for s in DEM}

def panel(lines, x=575, y0=40, dy=26):
    return "".join(T(x, y0 + k * dy, s, c) for k, (s, c) in enumerate(lines))

def fig_box():
    X, Y, base = plane()
    base += T(X(2.5), Y(2) - 8, "hypothesis", "mid t-gold it")
    frames = []
    for p in [(7, 1), (-3, 5), (6, -3), (2, 1)]:
        d = surpluses(p)
        m = max(d.values())
        body = C(X(p[0]), Y(p[1]), 6.5, "f-ink") + T(X(p[0]) + 10, Y(p[1]) - 10, "p", "it big b")
        # the positive surpluses, as distances to the faces of the box
        if d[(1, -1)] > 0:
            body += L(X(p[0]), Y(p[1]), X(4), Y(p[1]), "s-odd w2 dash")
        if d[(1, +1)] > 0:
            body += L(X(p[0]), Y(p[1]), X(1), Y(p[1]), "s-odd w2 dash")
        if d[(2, -1)] > 0:
            body += L(X(p[0]), Y(p[1]), X(p[0]), Y(2), "s-odd w2 dash")
        if d[(2, +1)] > 0:
            body += L(X(p[0]), Y(p[1]), X(p[0]), Y(-1), "s-odd w2 dash")
        lines = [(f"p = ({num(p[0])}, {num(p[1])})", "b big"), ("surplus of each slot:", "sm t-muted")]
        for s in DEM:
            star = d[s] == m
            txt = f"{SLOTNAME[s]}:  {num(d[s])}" + ("   \u2190 largest" if star and m > 0 else "")
            lines.append((txt, "b t-odd" if star and m > 0 else ("t-green" if d[s] <= 0 else "t-odd")))
        lines.append(("all demands met" if m <= 0 else f"distance to the box: {num(m)}", "b t-green" if m <= 0 else "t-muted"))
        frames.append(body + panel(lines, x=592, y0=60))
    return figure(800, 318, base, frames)

def fig_oracle():
    X, Y, base = plane()
    frames = []
    notes = {
        (7, 1): ["z\u2081 = \u22121 is promised", "z\u2082: anything"],
        (-3, 5): ["z\u2081 = +1 is promised", "z\u2082: anything, although", "p\u2082 is too high as well"],
        (6, -3): ["a tie: both are promised", "z\u2081 = \u22121 and z\u2082 = +1"],
        (2, 1): ["largest surplus < 0:", "no promise at all"],
    }
    for p in [(7, 1), (-3, 5), (6, -3), (2, 1)]:
        d = surpluses(p)
        m = max(d.values())
        px, py = X(p[0]), Y(p[1])
        body = C(px, py, 6.5, "f-ink")
        for i in (1, 2):
            forced = [s for s in DEM if s[0] == i and d[s] == m and m >= 0]
            if forced:
                h = forced[0][1]
                if i == 1:
                    body += A(px + 9 * h, py, px + 62 * h, py, "green", "w3")
                else:
                    body += A(px, py - 9 * h, px, py - 62 * h, "green", "w3")
            else:
                if i == 1:
                    body += L(px - 50, py, px + 50, py, "s-muted w2 dash") + T(px + 56, py + 5, "?", "t-muted b big")
                else:
                    body += L(px, max(py - 44, 8), px, py + 44, "s-muted w2 dash") + T(px + 8, py + 44, "?", "t-muted b big")
        body += C(px, py, 6.5, "f-ink")
        lines = [(f"p = ({num(p[0])}, {num(p[1])})", "b big")]
        if m >= 0:
            who = " and ".join(SLOTNAME[s] for s in DEM if d[s] == m)
            lines.append((f"largest surplus: {num(m)}", ""))
            lines.append((f"at {who}", ""))
        for k, s in enumerate(notes[p]):
            lines.append((s, "b t-green" if ("promised" in s and k == 0) or "tie" in s else "t-muted"))
        frames.append(body + panel(lines, x=592, y0=70))
    return figure(800, 318, base, frames)

def fig_adversary():
    X, Y, base = plane()
    frames = []

    def interval(lo, hi, col="even"):
        return (R(X(-8.6), Y(hi), X(8.6) - X(-8.6), Y(lo) - Y(hi), f"f-{col} soft")
                + L(X(-8.6), Y(hi), X(8.6), Y(hi), f"s-{col} dash") + L(X(-8.6), Y(lo), X(8.6), Y(lo), f"s-{col} dash"))

    def q(p2):
        px, py = X(7), Y(p2)
        return (C(px, py, 6.5, "f-ink") + A(px - 9, py, px - 60, py, "green", "w3")
                + A(px, py - 9, px, max(py - 44, 14), "muted", "w3") + T(px + 8, max(py - 30, 26), "up?", "t-muted b"))

    steps = [(-6, 6, None), (-6, 6, 0), (0, 6, 3), (3, 6, 4.5), (4.5, 6, None)]
    texts = [
        ["Bisection on p\u2082.", "Remaining interval: [\u22126, 6]"],
        ["Query p = (7, 0).", "Largest surplus: 3, at (1, \u22121).", "The answer on p\u2082 is free:", "the oracle says \u201cup\u201d."],
        ["We keep [0, 6].", "Query p = (7, 3).", "Surplus of (2, \u22121) is 1 < 3.", "Free again: \u201cup\u201d."],
        ["We keep [3, 6].", "Query p = (7, 4.5).", "Surplus of (2, \u22121) is 2.5 < 3.", "\u201cup\u201d."],
        ["We keep [4.5, 6].", "The box is gone.", "No promise was broken."],
    ]
    for k, (lo, hi, p2) in enumerate(steps):
        last = k == len(steps) - 1
        body = interval(lo, hi, "odd" if last else "even")
        if p2 is not None:
            body += q(p2)
        lines = [(s, ("b t-odd" if last and j == 1 else ("b" if j == 0 else ""))) for j, s in enumerate(texts[k])]
        frames.append(body + panel(lines, x=570, y0=70))
    return figure(800, 318, base, frames)

# --------------------------------------------------------------------------
# II. the running example: an arena with three vertices
# --------------------------------------------------------------------------

AX, BX, CX = 150, 400, 650

def edge_path(e, cy):
    return {
        "aa": f"M{AX-13},{cy-24} C{AX-46},{cy-84} {AX+46},{cy-84} {AX+13},{cy-25}",
        "bb": f"M{BX-13},{cy-27} C{BX-46},{cy-87} {BX+46},{cy-87} {BX+13},{cy-28}",
        "cc": f"M{CX-13},{cy-24} C{CX-46},{cy-84} {CX+46},{cy-84} {CX+13},{cy-25}",
        "ab": f"M{AX+26},{cy-10} Q{(AX+BX)/2},{cy-46} {BX-29},{cy-11}",
        "ba": f"M{BX-27},{cy+11} Q{(AX+BX)/2},{cy+46} {AX+26},{cy+11}",
        "bc": f"M{BX+27},{cy} L{CX-29},{cy}",
        "ca": f"M{CX-12},{cy+24} C{CX-80},{cy+112} {AX+80},{cy+112} {AX+13},{cy+25}",
    }[e]

def arena(cy, stops=False):
    """the running example: a (Even, priority 1), b (Odd, priority 2), c (Even, priority 0)"""
    s = ""
    for e in ["aa", "bb", "cc", "ab", "ba", "bc", "ca"]:
        s += P(edge_path(e, cy), "muted", "w2")
    s += C(AX, cy, 26, "f-card s-even w3") + R(BX - 26, cy - 26, 52, 52, "f-card s-odd w3", 4) + C(CX, cy, 26, "f-card s-even w3")
    for x, n in ((AX, "a"), (BX, "b"), (CX, "c")):
        s += T(x, cy + 7, n, "mid it b big")
    if not stops:
        s += T(AX - 36, cy + 5, "priority 1", "end sm t-muted")
        s += T(BX, cy + 48, "priority 2", "mid sm t-muted")
        s += T(CX + 36, cy + 5, "priority 0", "sm t-muted")
    else:
        s += T(AX - 36, cy - 12, "priority 1", "end sm t-muted")
        s += T(AX - 36, cy + 6, "stop 1/24\u00b2", "end sm b") + T(AX - 36, cy + 24, "pays 0", "end sm b t-odd")
        s += T(BX, cy + 48, "priority 2", "mid sm t-muted")
        s += T(BX, cy + 66, '<tspan class="b">stop 1/24\u00b3</tspan>   <tspan class="b t-even">pays 1</tspan>', "mid sm")
        s += T(CX + 36, cy - 12, "priority 0", "sm t-muted")
        s += T(CX + 36, cy + 6, "stop 1/24", "sm b") + T(CX + 36, cy + 24, "pays 1", "sm b t-even")
    return s

def hl(edges, cy, col="gold"):
    return "".join(P(edge_path(e, cy), col, "w5") for e in edges)

def nodes_over(cy, fills=None):
    fills = fills or {}
    s = C(AX, cy, 26, "s-even w3 " + fills.get("a", "f-card"))
    s += R(BX - 26, cy - 26, 52, 52, "s-odd w3 " + fills.get("b", "f-card"), 4)
    s += C(CX, cy, 26, "s-even w3 " + fills.get("c", "f-card"))
    for x, n in ((AX, "a"), (BX, "b"), (CX, "c")):
        s += T(x, cy + 7, n, "mid it b big")
    return s

def fig_arena():
    cy = 112
    base = arena(cy)
    cap = lambda s, c="": T(400, 250, s, "mid " + c)
    frames = [
        hl(["cc"], cy) + nodes_over(cy) + cap("From c, Even stays at c.   Priorities 0, 0, 0, \u2026   Even wins.", "t-even"),
        hl(["aa"], cy) + nodes_over(cy) + cap("From a, if Even stays at a:   priorities 1, 1, 1, \u2026   Odd wins.", "t-odd"),
        hl(["ab", "bb"], cy) + nodes_over(cy) + cap("Even moves to b and hopes that Odd stays there:   2, 2, 2, \u2026   Even would win.", "t-even"),
        hl(["ab", "ba"], cy) + nodes_over(cy) + cap("Odd sends the token back:   1, 2, 1, 2, \u2026   smallest seen forever: 1.   Odd wins.", "t-odd"),
        nodes_over(cy, {"a": "f-odd soft2", "b": "f-odd soft2", "c": "f-even soft2"})
        + cap("Winning regions: Odd wins from a and b, Even wins from c.", "b"),
    ]
    return figure(800, 258, base, frames)

def fig_stopping():
    cy = 104
    base = arena(cy, stops=True)
    cap = lambda s, c="": T(400, 250, s, "mid " + c)
    frames = [
        hl(["cc"], cy) + nodes_over(cy) + cap("Loop at c: the game stops at c and pays 1.   Value 1.", "t-even"),
        hl(["aa"], cy) + nodes_over(cy) + cap("Loop at a: the game stops at a and pays 0.   Value 0.", "t-odd"),
        hl(["ab", "ba"], cy) + nodes_over(cy) + cap("Cycle a b: each round stops at a with chance 1/24\u00b2, at b with chance 1/24\u00b3.", ""),
        hl(["ab", "ba"], cy) + nodes_over(cy) + cap("So it stops at a 24 times more often than at b:   Even gets about 1/25.", "t-odd"),
        nodes_over(cy, {"a": "f-odd soft2", "b": "f-odd soft2", "c": "f-even soft2"})
        + cap("Values: 0.04 at a,  0.04 at b,  1 at c.   Below 1/4: Odd wins.   Above 3/4: Even wins.", "b"),
    ]
    return figure(800, 258, base, frames)

def square(cx, cy, r, c):
    return R(cx - r, cy - r, 2 * r, 2 * r, c)

def fig_contraction():
    cx, cy = 215, 150
    base = C(cx, cy, 5, "f-gold") + T(cx + 9, cy + 18, "v*", "it b t-gold big")
    radii = [140, 87, 54, 33]
    pts = [(140, -60), (-60, -80), (-54, 30), (-20, -30)]
    names = ["x", "F(x)", "F\u00b2(x)", ""]
    frames = []
    msgs = [
        ["x has error u = \u2016x \u2212 v*\u2016\u221e", "v* lies in the square", "of radius u around\u2026 v*"],
        ["F(x) has error \u2264 \u03b2u"],
        ["F\u00b2(x) has error \u2264 \u03b2\u00b2u"],
        ["F\u00b3(x) has error \u2264 \u03b2\u00b3u"],
        ["Each step gains a factor \u03b2.", "With \u03b2 = 1 \u2212 s, halving the", "error takes about 1/s steps."],
    ]
    msgs[0] = ["x has error", "u = \u2016x \u2212 v*\u2016\u221e", "(largest coordinate error)"]
    for k in range(5):
        body = ""
        kk = min(k, 3)
        for j in range(kk + 1):
            body += square(cx, cy, radii[j], "f-none s-even " + ("w2" if j == kk else "dash"))
        for j in range(kk + 1):
            x, y = cx + pts[j][0], cy + pts[j][1]
            if j:
                x0, y0 = cx + pts[j - 1][0], cy + pts[j - 1][1]
                body += A(x0, y0, x0 + (x - x0) * 0.93, y0 + (y - y0) * 0.93, "muted", "")
            body += C(x, y, 5.5, "f-ink")
            dx = 9 if pts[j][0] > 0 else -9
            body += T(x + dx, y - 9, names[j], "it b" + (" end" if dx < 0 else ""))
        lines = [(s, "b big" if i == 0 else "") for i, s in enumerate(msgs[k])]
        frames.append(body + panel(lines, x=420, y0=110, dy=28))
    return figure(800, 300, base, frames)

def fig_keyfact():
    cx, cy = 235, 160
    xo, fo = (150, -45), (55, -100)
    xx, xy = cx + xo[0], cy + xo[1]
    fx, fy = cx + fo[0], cy + fo[1]
    base = C(cx, cy, 5, "f-gold") + T(cx - 9, cy + 20, "v*", "it b t-gold big end")
    pt_x = C(xx, xy, 6, "f-ink") + T(xx + 10, xy + 5, "x", "it b big")
    err = (L(cx, xy, xx, xy, "s-muted dash") + L(cx, cy, cx, xy, "s-muted dash")
           + T((cx + xx) / 2, xy - 9, "error u", "mid t-muted b")
           + T(cx - 8, (cy + xy) / 2 + 5, "smaller", "end sm t-muted"))
    big = square(cx, cy, 150, "f-none s-even w2")
    small = square(cx, cy, 105, "f-violet soft s-violet w2")
    pt_f = C(fx, fy, 6, "f-ink") + T(fx - 9, fy - 9, "F(x)", "it b big end") + A(xx, xy, fx + 6, fy + 3.5, "muted", "")
    h = A(xx, xy + 0.1, fx, xy + 0.1, "green", "w5")
    v = A(xx, xy, xx, fy, "odd", "w5")
    msgs = [
        ["Coordinate 1 has", "the largest error u."],
        ["v* is at the centre of", "the square of radius u.", "x is on its boundary."],
        ["F(x) lies in the square", "of radius \u03b2u < u."],
        ["One Bellman step."],
        ["Coordinate 1:", "F moves towards v*.", "It has no choice."],
        ["Coordinate 2:", "F may move away.", "Its sign can lie."],
    ]
    cols = ["", "", "t-violet", "", "t-green", "t-odd"]
    bodies = [
        err + pt_x,
        err + big + pt_x,
        big + small + pt_x,
        big + small + pt_f + pt_x,
        big + small + pt_f + h + pt_x,
        big + small + pt_f + h + v + pt_x,
    ]
    frames = []
    for b, m, c in zip(bodies, msgs, cols):
        frames.append(b + panel([(s, "b big " + c if i == 0 else "big " + c) for i, s in enumerate(m)], x=470, y0=120, dy=30))
    return figure(800, 322, base, frames)

def fig_liar():
    X = lambda v: 200 + v * 500
    rows = [("a", "Even", 46, 0.04, 0.5), ("b", "Odd", 118, 0.04, 0.25), ("c", "Even", 190, 1, 1)]
    vstar = {"a": "v* \u2248 0.04", "b": "v* \u2248 0.04", "c": "v* = 1"}
    zs = {"a": "z = 1/2", "b": "z = 1/4"}
    base = ""
    for n, who, y, v, z in rows:
        base += L(X(-0.1), y, X(1.1), y)
        for t in (0, 0.25, 0.5, 0.75, 1):
            base += L(X(t), y - 4, X(t), y + 4)
            if n == "c":
                base += T(X(t), y + 40, {0: "0", 0.25: "1/4", 0.5: "1/2", 0.75: "3/4", 1: "1"}[t], "mid sm t-muted")
        base += T(40, y + 5, n, "it b big") + T(58, y + 5, f"({who})", "sm " + ("t-even" if who == "Even" else "t-odd"))
        base += diamond(X(v), y, 7) + T(X(v), y - 13, vstar[n], "mid sm t-gold b")
    dots = ""
    for n, who, y, v, z in rows:
        if n == "c":
            dots += C(X(z), y, 9, "f-none s-ink w2") + T(X(z) - 14, y + 21, "z = 1: exact", "sm b end")
        else:
            dots += C(X(z), y, 6, "f-ink") + T(X(z), y + 21, zs[n], "mid sm b")
    ya, yb = rows[0][2], rows[1][2]
    arr_a = A(X(0.5) - 9, ya, X(0.5) - 80, ya, "green", "w5") + T(X(0.56), ya - 12, "sign \u2212: go down.  Correct.", "t-green b")
    arr_b = A(X(0.25) + 9, yb, X(0.25) + 80, yb, "odd", "w5") + T(X(0.46), yb - 12, "sign +: go up.  Wrong!", "t-odd b")
    cap = lambda s: T(400, 256, s, "mid t-muted")
    frames = [
        dots + cap("errors: 0.46 at a,  0.21 at b,  0 at c.   The largest error is at a."),
        dots + arr_a + cap("at a, the coordinate of largest error, the sign of F(z) \u2212 z is right"),
        dots + arr_a + arr_b + cap("at b the sign of F(z) \u2212 z points away from v*"),
    ]
    return figure(800, 262, base, frames)

def fig_grid():
    y = 78
    X = lambda v: 400 + v * 27.5
    base = L(X(-12.5), y, X(12.5), y)
    for k in range(-12, 13):
        base += L(X(k), y - 4, X(k), y + 4)
    v = 0.4
    base += diamond(X(v), y, 7) + T(X(v), y - 14, "v*\u1d62", "mid it b t-gold")
    base += L(X(-12), y + 22, X(-11), y + 22, "s-muted") + T(X(-11.5), y + 40, "\u0394", "mid sm t-muted")
    band = R(X(v - 4), y - 9, X(v + 4) - X(v - 4), 18, "f-gold soft2") + T(X(v), y + 34, "v*\u1d62 \u00b1 1/8", "mid t-gold b")
    brk = (L(X(-4), y - 20, X(-4), y + 20, "s-green w3") + L(X(5), y - 20, X(5), y + 20, "s-green w3")
           + R(X(-4), y - 9, X(5) - X(-4), 18, "f-green soft")
           + T(X(-4), y - 28, "demand of (i, +1)", "end sm t-green b") + T(X(5), y - 28, "demand of (i, \u22121)", "sm t-green b"))
    pt = C(X(2), y, 6, "f-ink") + T(X(2), y + 34, "\u0394p\u1d62", "mid b it")
    cap = lambda s, c="t-muted": T(400, 150, s, "mid " + c)
    frames = [
        band + cap("the target: within 1/8 of the fixed point"),
        band + brk + cap("floors round the two demands outwards, to the grid: less than \u0394 lost on each side"),
        brk + pt + cap("any price meeting both demands:  |\u0394p\u1d62 \u2212 v*\u1d62| < 1/8 + \u0394 < 1/4", "t-green b"),
    ]
    return figure(800, 158, base, frames)

# --------------------------------------------------------------------------
# III. the algorithm
# --------------------------------------------------------------------------

EXPERT = [((1, +1), 5), ((2, -1), -1), ((3, +1), 2), ((1, -1), -7)]

def fig_expert():
    ys = [52, 84, 116, 148, 184]
    zero, sc = 560, 26
    slot = lambda s: f"({s[0]}, {'+1' if s[1] > 0 else MINUS + '1'})"
    base = T(40, 20, "slot", "sm t-muted") + T(150, 20, "bid", "sm t-muted") + T(250, 20, "signed price", "sm t-muted") + T(zero, 20, "utility = bid \u2212 signed price", "mid sm t-muted")
    for (s, b), y in zip(EXPERT, ys):
        base += T(40, y + 5, slot(s), "b") + T(165, y + 5, num(b), "mid b")
    base += T(40, ys[4] + 5, "abstain", "it t-muted") + L(zero, 34, zero, 204, "ax")
    base += L(30, 166, 420, 166, "thin")

    def frame(y, note, extra=""):
        us = [b - s[1] * y[s[0] - 1] for s, b in EXPERT] + [0]
        best = max(range(5), key=lambda k: (us[k], k == 4))
        body = T(470, 20, "", "")
        for k, yy in enumerate(ys):
            u = us[k]
            if k < 4:
                s = EXPERT[k][0]
                body += T(290, yy + 5, num(s[1] * y[s[0] - 1]), "mid")
            col = "green" if k == best else "muted"
            w = abs(u) * sc
            body += R(zero if u >= 0 else zero - w, yy - 10, max(w, 2), 20, f"f-{col} " + ("" if k == best else "soft2"))
            body += T(zero + w + 10 if u >= 0 else zero - w - 10, yy + 5, num(u), ("b t-green" if k == best else "t-muted") + ("" if u >= 0 else " end"))
        body += T(40, 226, f"price y = ({num(y[0])}, {num(y[1])}, {num(y[2])})", "b")
        body += T(300, 226, note, "b t-green")
        return body + extra

    frames = [
        frame((2, 3, 4), "best option: bet on (1, +1), utility 3"),
        frame((6, 0, 4), "every bid is beaten: abstain, utility 0"),
        frame((2, 3, 4), "bet on (1, +1): wins if the feedback on p\u2081 is +1"),
    ]
    return figure(800, 236, base, frames)

def fig_market():
    X = lambda y: 90 + 80 * (y + 1)
    Y = lambda u: 232 - 34 * u
    base = L(X(-1), Y(0), X(7) + 12, Y(0)) + L(X(-1), Y(0), X(-1), Y(6) - 8)
    for v in range(0, 8):
        base += L(X(v), Y(0) - 4, X(v), Y(0) + 4) + T(X(v), Y(0) + 22, str(v), "mid sm t-muted")
    for u in range(1, 7):
        base += L(X(-1) - 4, Y(u), X(-1) + 4, Y(u)) + T(X(-1) - 10, Y(u) + 5, str(u), "end sm t-muted")
    base += T(X(7) + 20, Y(0) + 5, "y", "it big") + T(X(-1) + 10, Y(6) - 6, "utility", "sm t-muted")
    hinge = lambda pts, col, c="w2": poly([(X(a), Y(b)) for a, b in pts], f"s-{col} f-none {c}")
    Apts = [(-1, 5), (4, 0), (7, 0)]
    Bpts = [(-1, 0), (1, 0), (7, 6)]
    Cpts = [(-1, 3), (2, 0), (7, 0)]
    Phi = [(-1, 8 / 3), (1, 4 / 3), (2, 1), (4, 1), (7, 2)]
    a = hinge(Apts, "even") + T(X(-0.2), Y(4.45) , "A: slot (1, +1), bid 4", "t-even b")
    b = hinge(Bpts, "odd") + T(X(5.1), Y(5.3), "B: slot (1, \u22121), bid \u22121", "t-odd b end")
    c = hinge(Cpts, "violet") + T(X(-0.9), Y(0.42), "C: (1, +1), bid 2", "t-violet b")
    phi = hinge(Phi, "ink", "w5") + T(X(6.1), Y(1.25), "\u03a6", "b big it")
    mn = L(X(2), Y(1), X(4), Y(1), "s-gold w5") + L(X(2), Y(1), X(2), Y(0), "s-gold dash") + L(X(4), Y(1), X(4), Y(0), "s-gold dash") \
        + T(X(3), Y(0) - 8, "minimum", "mid t-gold b")
    cap = lambda s: T(400, 278, s, "mid t-muted")
    frames = [
        a + cap("expert A bids 4 on (1, +1): its utility is max(0, 4 \u2212 y). It wants the price to go up."),
        a + b + cap("expert B bids \u22121 on (1, \u22121): its utility is max(0, \u22121 + y). It wants the price to go down."),
        a + b + c + cap("expert C bids 2 on (1, +1): utility max(0, 2 \u2212 y)"),
        a + b + c + phi + cap("\u03a6 is the weighted average (here all weights are 1): convex, piecewise linear"),
        a + b + c + phi + mn + cap("on [2, 4]: A pulls up, B pulls down, C abstains. The bets balance."),
    ]
    return figure(800, 284, base, frames)

BARS_Y = [7, 6, 5, 4, 2, 1, 0, -2]
BARS_X = [3, 2, 3, 1, 3, 2, -1, 0]

def bars_base(zero, sc, label="surplus"):
    bx = lambda k: 120 + k * 78
    s = L(80, zero, 760, zero)
    for k in range(8):
        s += T(bx(k) + 22, zero + 62, f"s{'\u2081\u2082\u2083\u2084\u2085\u2086\u2087\u2088'[k]}", "mid it")
    s += T(72, zero + 5, "0", "end sm t-muted") + T(760, 30, label, "sm t-muted end")
    return bx, s

def bar(bx, zero, sc, k, v, c, w=44, dx=0):
    h = abs(v) * sc
    return R(bx(k) + dx, zero - h if v >= 0 else zero, w, max(h, 2), c, 2)

def fig_seen():
    zero, sc = 176, 20
    bx, base = bars_base(zero, sc, "surplus at the proposal y")
    allb = "".join(bar(bx, zero, sc, k, v, "f-even soft2") for k, v in enumerate(BARS_Y))
    top = bar(bx, zero, sc, 0, 7, "f-green") + T(bx(0) + 22, zero - 148, "honest", "mid t-green b")
    qs = "".join(T(bx(k) + 22, zero - max(v, 0) * sc - 8, "?", "mid t-muted b big") for k, v in enumerate(BARS_Y) if k)
    rest = "".join(bar(bx, zero, sc, k, v, "f-muted soft2") for k, v in enumerate(BARS_Y) if k)
    mine = "".join(C(bx(k) + 22, zero + 80, 7, "f-violet") for k in (2, 4, 5, 7))
    cap = lambda s, c="t-muted": T(400, 292, s, "mid " + c)
    frames = [
        allb + cap("the hidden hypothesis has 8 slots; here they are, sorted by surplus"),
        rest + top + qs + cap("the oracle is honest at the largest one only"),
        rest + top + qs + mine + cap("an expert with perfect bids on these four slots learns nothing reliable", "t-violet b"),
    ]
    return figure(800, 298, base, frames)

def fig_amplify():
    zero, sc = 176, 20
    bx, base = bars_base(zero, sc, "")
    thr = L(80, zero - 3 * sc, 760, zero - 3 * sc, "s-gold w2 dash") + T(764, zero - 3 * sc + 5, "t\u2032", "t-gold b it")
    aty = "".join(bar(bx, zero, sc, k, v, "f-even soft2") for k, v in enumerate(BARS_Y))
    aty_thin = "".join(bar(bx, zero, sc, k, v, "f-even soft2", w=20) for k, v in enumerate(BARS_Y))
    atx = "".join(bar(bx, zero, sc, k, v, "f-ink", w=20, dx=24) for k, v in enumerate(BARS_X))
    leg = (R(560, 16, 14, 14, "f-even soft2") + T(580, 28, "at y", "sm") + R(630, 16, 14, 14, "f-ink") + T(650, 28, "at the child's x", "sm"))
    ok = ""
    for k in range(8):
        if BARS_Y[k] >= 3:
            ok += T(bx(k) + 22, zero + 86, "\u2713", "mid t-green b big")
        else:
            ok += T(bx(k) + 22, zero + 86, "?", "mid t-muted b big")
    cap = lambda s, c="t-muted": T(400, 290, s, "mid " + c)
    frames = [
        aty + thr + cap("surpluses at the proposal y, and a threshold t\u2032"),
        aty_thin + atx + thr + leg + cap("the child returns x with every surplus \u2264 t\u2032"),
        aty_thin + atx + thr + leg + ok + cap("above t\u2032 at y: the surplus did not go up, so the signed price did not go down", "t-green b"),
    ]
    return figure(800, 296, base, frames)

def fig_probe():
    node = lambda hot: R(40, 26, 300, 60, "f-card w2 " + ("s-gold" if hot else "s-muted"), 10) + T(190, 62, "node, depth l", "mid b")
    child = lambda hot: (f'<path d="M190,150 L80,262 L300,262 Z" class="f-card w2 {"s-gold" if hot else "s-muted"}"/>'
                         + T(190, 232, "child, depth l + 1", "mid b sm"))
    oracle = lambda hot: R(520, 178, 240, 56, "f-card w2 " + ("s-gold" if hot else "s-muted"), 10) + T(640, 212, "sign oracle", "mid b")
    wy = 104
    lab = T(40, wy - 6, "weight of one expert", "sm t-muted")
    full = R(40, wy, 300, 18, "f-even soft2 s-even")
    kept = R(40, wy, 225, 18, "f-even soft2 s-even") + T(152, wy + 14, "(1 \u2212 \u03c7) w", "mid sm b")
    sent = R(265, wy, 75, 18, "f-gold soft2 s-gold") + T(302, wy + 14, "\u03c7 w", "mid sm b")
    step = lambda k, s1, s2="": T(400, 52, f"{k}.", "b big t-gold") + T(424, 52, s1, "b big") + T(424, 78, s2, "")
    frames = [
        node(True) + child(False) + oracle(False) + lab + full + step(1, "propose y", "a minimiser of \u03a6 for the current weights"),
        node(True) + child(False) + oracle(False) + lab + kept + sent + A(302, wy + 22, 232, 158, "gold", "w3")
        + step(2, "split the weights", "the child gets a share \u03c7, and y joins its history"),
        node(False) + child(True) + oracle(False) + lab + kept + A(150, 150, 150, wy + 24, "gold", "w3") + T(142, 142, "x, w\u2032", "end b it")
        + step(3, "the child returns", "a price x and its final weights w\u2032"),
        node(True) + child(False) + oracle(True) + lab + kept + A(340, 70, 518, 190, "ink", "w2") + T(446, 124, "x", "b it")
        + A(518, 216, 344, 86, "green", "w2") + T(404, 178, "z", "b it t-green")
        + step(4, "one oracle query, at x", "feedback at y: sign(x\u1d62 \u2212 y\u1d62); on a tie, z\u1d62"),
        node(True) + child(False) + oracle(False) + lab
        + R(40, wy, 225, 18, "f-even soft2 s-even") + R(265, wy, 30, 18, "f-green soft2 s-green") + R(295, wy, 60, 18, "f-gold soft2 s-gold")
        + T(152, wy + 14, "(1 \u2212 \u03c7) w", "mid sm b") + T(280, wy + 36, "\u00d7(1 + \u03b7g)", "mid sm b t-green") + T(325, wy + 14, "w\u2032", "mid sm b")
        + step(5, "recombine", "w \u2190 (1 \u2212 \u03c7)\u00b7w\u00b7(1 + \u03b7g) + w\u2032,   g \u2208 {\u22121, 0, +1}"),
    ]
    return figure(800, 276, "", frames)

def fig_tree():
    root = (400, 34)
    kids = [(160, 122), (400, 122), (640, 122)]
    leaves = [[(kx + dx, 208) for dx in (-70, 0, 70)] for kx, _ in kids]
    base = ""
    for k, kid in enumerate(kids):
        base += L(root[0], root[1], kid[0], kid[1], "s-muted")
        for lf in leaves[k]:
            base += L(kid[0], kid[1], lf[0], lf[1], "s-muted")
    def node(p, state="idle", r=15):
        c = {"idle": "f-card s-muted w2", "on": "f-gold s-gold w2", "done": "f-green soft2 s-green w2"}[state]
        return C(p[0], p[1], r, c)
    def tree(states):
        s = node(root, states.get("r", "idle"), 18)
        for k, kid in enumerate(kids):
            s += node(kid, states.get(f"{k}", "idle"))
            for j, lf in enumerate(leaves[k]):
                s += node(lf, states.get(f"{k}{j}", "idle"), 12)
        return s
    base += tree({})
    cap = lambda s1, s2="": T(400, 258, s1, "mid b") + T(400, 282, s2, "mid t-muted")
    star = lambda p: T(p[0] - 22, p[1] + 5, "oracle", "sm t-green b end")
    sub = lambda k, st: {f"{k}": st, **{f"{k}{j}": st for j in range(3)}}
    frames = [
        tree({"r": "on"}) + cap("root: proposes y\u2081", "sends a share of every weight to its first child"),
        tree({"0": "on"}) + cap("child 1, history (y\u2081): proposes y\u2081\u2081", "sends a share to a leaf"),
        tree({"00": "on"}) + cap("leaf, history (y\u2081, y\u2081\u2081): returns the median of its history, x\u2081\u2081", "and its weights, unchanged"),
        tree({"0": "on", "00": "done"}) + star(leaves[0][0]) + cap("child 1: queries the oracle at x\u2081\u2081, updates the weights", "then proposes y\u2081\u2082"),
        tree({"00": "done", "01": "on"}) + cap("second leaf, history (y\u2081, y\u2081\u2082): returns x\u2081\u2082"),
        tree({"00": "done", "01": "done", "02": "on"}) + cap("third leaf, history (y\u2081, y\u2081\u2083): returns x\u2081\u2083"),
        tree({"r": "on", **sub(0, "done")}) + star(kids[0]) + cap("child 1 returns x\u2081 = median(x\u2081\u2081, x\u2081\u2082, x\u2081\u2083)", "root: queries the oracle at x\u2081, updates, proposes y\u2082"),
        tree({**sub(0, "done"), **sub(1, "on")}) + cap("child 2: the same, with history (y\u2082)"),
        tree({**sub(0, "done"), **sub(1, "done"), **sub(2, "on")}) + cap("child 3: the same, with history (y\u2083)"),
        tree({"r": "done", **sub(0, "done"), **sub(1, "done"), **sub(2, "done")}) + cap("root returns median(x\u2081, x\u2082, x\u2083)", "one oracle query per probe: 12 here"),
    ]
    return figure(800, 290, base, frames)

def fig_median():
    X = lambda v: 80 + v * 50
    Y = lambda v: 256 - v * 40
    pts = [(1, 4), (2, 1), (3, 5), (6, 2), (7, 3)]
    base = L(X(0), Y(0), X(8.4), Y(0)) + L(X(0), Y(0), X(0), Y(6.2))
    for v in range(1, 9):
        base += L(X(v), Y(0) - 3, X(v), Y(0) + 3) + T(X(v), Y(0) + 20, str(v), "mid sm t-muted")
    for v in range(1, 7):
        base += L(X(0) - 3, Y(v), X(0) + 3, Y(v)) + T(X(0) - 9, Y(v) + 5, str(v), "end sm t-muted")
    base += T(X(8.4) + 8, Y(0) + 5, "p\u2081", "it big") + T(X(0) + 8, Y(6.2) + 12, "p\u2082", "it big")
    dots = "".join(C(X(a), Y(b), 6, "f-ink") for a, b in pts)
    base += dots
    med = (L(X(3), Y(0), X(3), Y(3), "s-gold dash") + L(X(0), Y(3), X(3), Y(3), "s-gold dash") + diamond(X(3), Y(3), 8)
           + T(X(3) - 12, Y(3) - 9, "median", "t-gold b end"))
    dem = R(X(4), Y(6.2), X(8.4) - X(4), Y(0) - Y(6.2), "f-green soft") + L(X(4), Y(0), X(4), Y(6.2), "s-green w3") + T(X(4) + 8, Y(6.2) + 14, "demand: p\u2081 \u2265 4", "t-green b")
    bad = "".join(C(X(a), Y(b), 12, "f-none s-odd w3") for a, b in pts if a < 4)
    txt = lambda lines: panel([(s, "b big" if i == 0 else "big") for i, s in enumerate(lines)], x=540, y0=110, dy=30)
    frames = [
        med + txt(["Coordinatewise median:", "(3, 3).", "Not one of the points."]),
        dem + med + txt(["A one-sided demand.", "The median fails it."]),
        dem + med + bad + txt(["Then 3 of the 5 points", "fail it as well:", "a strict majority."]),
    ]
    return figure(800, 290, base, frames)

# --------------------------------------------------------------------------
# IV. the analysis
# --------------------------------------------------------------------------

SUB = "\u2081\u2082\u2083\u2084\u2085\u2086\u2087\u2088"

def fig_boost():
    x0, u = 60, 440
    delta = 0.18
    surp = [4, 2, 0, -1, -3, -5]
    def row(y, masses, cols, h=30):
        s, x = "", x0
        for k, m in enumerate(masses):
            w = m * u
            s += R(x, y, w, h, cols[k] + " s-ink")
            if w > 26:
                s += T(x + w / 2, y + 20, "s" + SUB[k], "mid it")
            x += w
        return s
    m0 = [1 / 6] * 6
    m1 = [4 / 6, (delta - 1 / 6) * 4 + (2 / 6 - delta)] + [1 / 6] * 4
    m2 = [m / 1.54 for m in m1]
    plain = ["f-even soft"] * 6
    hot = ["f-gold soft2", "f-even soft"] + ["f-even soft"] * 4
    r1 = row(46, m0, plain)
    sur = "".join(T(x0 + (k + 0.5) * u / 6, 96, num(v), "mid sm t-muted") for k, v in enumerate(surp)) + T(x0 + u + 14, 96, "surplus at y", "sm t-muted")
    lab1 = T(x0 + u + 14, 66, "m\u2080: mass 1/6 each", "")
    br = (R(x0, 46, delta * u, 30, "f-gold soft2") + L(x0 + delta * u, 38, x0 + delta * u, 84, "s-gold w3")
          + T(x0 + delta * u + 6, 36, "\u03b4 = 0.18", "t-gold b sm"))
    r2 = row(128, m1, hot) + T(x0, 122, "\u00d7 4 on the first \u03b4", "t-gold b")
    r3 = row(204, m2, hot) + T(x0 + u + 14, 224, "\u00f7 Z = 1.54:  m\u2081", "b")
    nums = "".join(T(x0 + (sum(m2[:k]) + m2[k] / 2) * u, 254, f"{m2[k]:.2f}", "mid sm t-muted") for k in range(6))
    frames = [
        r1 + sur + lab1,
        r1 + br + sur + lab1,
        r1 + br + sur + lab1 + r2,
        r1 + br + sur + lab1 + r2 + r3 + nums,
    ]
    return figure(800, 262, "", frames)

def fig_lightheavy():
    X = lambda r: 80 + r * 480
    Y = lambda s: 136 - 21 * s
    delta = 0.18
    base = L(X(0), Y(-5.4), X(0), Y(4.8)) + L(X(0), Y(0), X(1) + 10, Y(0), "thin")
    base += T(X(0) - 8, Y(4.8) + 4, "surplus", "end sm t-muted") + T(X(1) + 14, Y(-5.4) + 4, "mass", "sm t-muted")
    base += L(X(0), Y(-5.4), X(1) + 10, Y(-5.4))
    for r, lab in ((0, "0"), (1, "1")):
        base += T(X(r), Y(-5.4) + 18, lab, "mid sm t-muted")
    base += L(X(delta), Y(-5.4), X(delta), Y(4.8), "s-gold dash") + T(X(delta), Y(-5.4) + 18, "\u03b4", "mid t-gold b")
    for s in (4, 2, 0, -2, -4):
        base += T(X(0) - 8, Y(s) + 5, num(s), "end sm t-muted")
    def stairs(surp, above):
        s = ""
        for k, v in enumerate(surp):
            a, b = k / 6, (k + 1) / 6
            col = "f-odd soft2 s-odd" if v > above else "f-even soft s-even"
            s += R(X(a), min(Y(v), Y(0)), X(b) - X(a), abs(Y(v) - Y(0)) or 2, col)
            s += T((X(a) + X(b)) / 2, Y(v) - 6 if v >= 0 else Y(v) + 16, "s" + SUB[k], "mid it sm")
        return s
    thr = lambda v, col, name: L(X(0), Y(v), X(1) + 10, Y(v), f"s-{col} w3") + T(X(1) + 16, Y(v) + 5, name, f"t-{col} b it")
    txt = lambda lines, c="": panel([(s, "b big " + c if i == 0 else "") for i, s in enumerate(lines)], x=645, y0=60, dy=26)
    light, heavy = [4, 0, 0, -1, -3, -5], [4, 2, 0, -1, -3, -5]
    frames = [
        stairs(light, 0) + thr(0, "ink", "t\u2080") + txt(["Light", "mass above t\u2080:", "1/6 \u2264 \u03b4.", "The child keeps t\u2080."]),
        stairs(heavy, 0) + thr(0, "ink", "t\u2080") + txt(["Heavy", "mass above t\u2080:", "2/6 > \u03b4.", "Choose a pivot."], "t-odd"),
        stairs(heavy, 0) + thr(0, "ink", "t\u2080") + thr(4, "violet", "t\u2081 = 4") + C(X(0.08), Y(4), 6, "f-violet")
        + txt(["Rank z < 1/6", "pivot s\u2081,", "child threshold 4."], "t-violet"),
        stairs(heavy, 0) + thr(0, "ink", "t\u2080") + thr(2, "violet", "t\u2081 = 2") + C(X(0.173), Y(2), 6, "f-violet")
        + txt(["Rank 1/6 \u2264 z < \u03b4", "pivot s\u2082,", "child threshold 2."], "t-violet"),
    ]
    return figure(800, 270, base, frames)

def fig_mass():
    Z = 1.54
    vals = [1 / 6]
    ops = ["N", "N", "N", "B", "B", "B", "B"]
    for o in ops:
        vals.append(vals[-1] * (4 / Z if o == "B" else 1 / Z))
    zero, sc = 176, 70
    bx = lambda k: 110 + k * 84
    base = L(80, zero, 780, zero) + L(80, zero - sc, 780, zero - sc, "s-odd dash") + T(74, zero - sc + 5, "1", "end t-odd b")
    base += T(74, zero + 5, "0", "end sm t-muted") + T(40, 24, "mass of the slot s", "sm t-muted")
    for k in range(8):
        base += T(bx(k) + 24, zero + 36, f"level {k}", "mid sm t-muted")
    frames = []
    for n in range(8):
        body = ""
        for k in range(n + 1):
            v = vals[k]
            last_bad = (k == 7)
            col = "f-odd" if last_bad else ("f-gold soft2" if k and ops[k - 1] == "B" else "f-even soft2")
            body += R(bx(k), zero - v * sc, 48, v * sc, col, 2)
            body += T(bx(k) + 24, zero - v * sc - 7, f"{v:.2f}", "mid sm b" + (" t-odd" if last_bad else ""))
            if k:
                body += T(bx(k) + 24, zero + 18, "\u00d7 4/Z" if ops[k - 1] == "B" else "\u00d7 1/Z", "mid sm " + ("t-gold b" if ops[k - 1] == "B" else "t-muted"))
        if n == 0:
            body += T(430, 240, "N = 3, D = 7: the slot starts with mass 1/6", "mid t-muted")
        elif n < 7:
            body += T(430, 240, "boosted at 4 of the 7 levels at least: here the worst order", "mid t-muted")
        else:
            body += T(430, 240, "mass 2.08 > 1: impossible. So no slot is above the threshold at a leaf.", "mid t-odd b")
        frames.append(body)
    return figure(800, 248, base, frames)

def fig_pivot():
    zero, sc = 172, 30
    gx = [150, 330, 510]
    names = ["(a, +1)", "(b, +1)", "(c, +1)"]
    ay, axx = [4, 2, 0], [3, 3, 0]
    base = L(90, zero, 640, zero)
    for x, n in zip(gx, names):
        base += T(x + 40, zero + 22, n, "mid b")
    base += R(660, 20, 14, 14, "f-even soft2") + T(680, 32, "at y", "sm") + R(660, 42, 14, 14, "f-ink") + T(680, 54, "at x", "sm")
    by = "".join(R(x, zero - v * sc, 36, max(v * sc, 2), "f-even soft2", 2) + T(x + 18, zero - v * sc - 6, str(v), "mid sm b t-even") for x, v in zip(gx, ay))
    bxs = "".join(R(x + 44, zero - v * sc, 36, max(v * sc, 2), "f-ink", 2) + T(x + 62, zero - v * sc - 6, str(v), "mid sm b") for x, v in zip(gx, axx))
    thr = lambda v, col, s: L(90, zero - v * sc, 640, zero - v * sc, f"s-{col} w3 dash") + T(646, zero - v * sc + 5, s, f"t-{col} b")
    cap = lambda s1, s2="", c="": T(400, 222, s1, "mid b " + c) + T(400, 246, s2, "mid t-muted")
    frames = [
        by + cap("proposal y: surpluses 4, 2, 0", "the mass above the threshold 0 is 2/6 > \u03b4: a heavy probe"),
        by + bxs + cap("the child returns x: surpluses 3, 3, 0", "one return, to be tested against several thresholds"),
        by + bxs + thr(4, "green", "4") + cap("pivot (a, +1), threshold 4: x succeeds, since 3 \u2264 4", "so the feedback on (a, +1) is certified: its surplus went from 4 to 3", "t-green"),
        by + bxs + thr(2, "odd", "2") + cap("pivot (b, +1), threshold 2: x fails, since 3 > 2", "induction on the child: its right experts are rich", "t-odd"),
        by + bxs + thr(4, "green", "4") + thr(2, "odd", "2") + cap("ranks: \u03bb = 1/6 succeed, \u03b4 \u2212 \u03bb = 1/75 fail", "the proof averages the two bounds over the pivot rank"),
    ]
    return figure(800, 254, base, frames)

PALETTE = ["#1d5fd1", "#cf3a2f", "#1b7f4b", "#b86e00", "#7446d8", "#0e8a8a", "#c2410c", "#64748b",
           "#be185d", "#4d7c0f", "#1e3a8a", "#92400e", "#6d28d9", "#0f766e", "#9f1239", "#475569"]

def fig_cells():
    X = lambda v: 200 + v * 20
    Y = lambda v: 128 - v * 20
    lines1 = [("v", 0.5), ("h", -1.5), ("d", 2.5)]
    lines2 = lines1 + [("v", -2.5), ("h", 2.5), ("d", -1.5)]
    base = T(X(5.9), Y(-5.6), "x\u2081", "it") + T(X(-5.9), Y(5.5), "x\u2082", "it end")
    base += L(X(-5.6), Y(-5.6), X(5.6), Y(-5.6), "thin") + L(X(-5.6), Y(-5.6), X(-5.6), Y(5.6), "thin")
    def side(kind, c, a, b):
        return {"v": a - c, "h": b - c, "d": (a - b) - c}[kind] > 0
    def draw(lines):
        s, cells = "", {}
        for a in range(-5, 6):
            for b in range(-5, 6):
                key = tuple(side(k, c, a, b) for k, c in lines)
                idx = cells.setdefault(key, len(cells))
                s += f'<circle cx="{X(a):.1f}" cy="{Y(b):.1f}" r="5.5" fill="{PALETTE[idx % len(PALETTE)]}"/>'
        for k, c in lines:
            if k == "v":
                s += L(X(c), Y(-5.6), X(c), Y(5.6), "s-ink w2")
            elif k == "h":
                s += L(X(-5.6), Y(c), X(5.6), Y(c), "s-ink w2")
            else:
                lo, hi = max(-5.6, -5.6 + c), min(5.6, 5.6 + c)
                s += L(X(lo), Y(lo - c), X(hi), Y(hi - c), "s-ink w2")
        return s, len(cells)
    txt = lambda lines: panel([(s, "b big" if i == 0 else "") for i, s in enumerate(lines)], x=370, y0=70, dy=27)
    d0, n0 = draw([])
    d1, n1 = draw(lines1)
    d2, n2 = draw(lines2)
    frames = [
        d0 + txt(["Before any proposal", "one group, seen in dimension 2:", "a point = the bids of one expert.", "One cell, one common weight."]),
        d1 + txt(["After proposal 1", "the options are compared:", "lines x\u2081 = c, x\u2082 = c, x\u2081 \u2212 x\u2082 = c.", f"{n1} cells, {n1} weights."]),
        d2 + txt(["After proposal 2", "three more lines.", f"{n2} cells, {n2} weights."]),
        d2 + txt(["After P proposals", sup("O(P^{2}) cells in this picture,"), sup("O(P^{4}) in dimension 4."), sup("A new plane meets O(P^{3}) cells.")]),
    ]
    return figure(800, 256, base, frames)

def sup(s):
    """'n^{161} (d+1)^{5}' -> tspans with raised exponents"""
    return re.sub(r"\^\{(.*?)\}", lambda m: f'<tspan dy="-7" font-size="12">{m.group(1)}</tspan><tspan dy="7">\u200a</tspan>', s)

def hbars(rows, scale, W=800, x0=250):
    H = 16 + 38 * len(rows)
    s = ""
    for k, (name, v, col, lab) in enumerate(rows):
        y = 10 + k * 38
        s += T(x0 - 12, y + 19, name, "end b")
        s += R(x0, y, v * scale, 26, f"f-{col} soft2 s-{col}", 4)
        s += T(x0 + v * scale + 10, y + 19, sup(lab), f"b t-{col}")
    return figure(W, H, s)

def fig_exp_queries():
    return hbars([("OpenAI, Nov 2026", 60, "muted", "N^{60} \u00b7 L"), ("Comin, Dec 2026", 38.5, "gold", "N^{38.5} \u00b7 L")], 7.5)

def fig_exp_total():
    return hbars([("full market", 161, "muted", "n^{161} (d+1)^{5}"),
                  ("sampled market", 159, "gold", "n^{159} (d+1)^{4}"),
                  ("Hajiaghayi\u2013Mittal search", 40, "green", "n^{40} (d+1)")], 2.6)

FIGS = {
    "bisection": fig_bisection, "slots": fig_slots, "box": fig_box, "oracle": fig_oracle,
    "adversary": fig_adversary, "arena": fig_arena, "stopping": fig_stopping,
    "contraction": fig_contraction, "keyfact": fig_keyfact, "liar": fig_liar, "grid": fig_grid,
    "expert": fig_expert, "market": fig_market, "seen": fig_seen, "amplify": fig_amplify,
    "probe": fig_probe, "tree": fig_tree, "median": fig_median, "boost": fig_boost,
    "lightheavy": fig_lightheavy, "mass": fig_mass, "pivot": fig_pivot, "cells": fig_cells,
    "exp-queries": fig_exp_queries, "exp-total": fig_exp_total,
}

def main():
    path = DECK / "index.html"
    html = path.read_text(encoding="utf-8")
    missing = []
    for name, fn in FIGS.items():
        pat = re.compile(r"(<!-- svg:%s -->)(.*?)(<!-- /svg:%s -->)" % (re.escape(name), re.escape(name)), re.S)
        if not pat.search(html):
            missing.append(name)
            continue
        svg = fn()
        html = pat.sub(lambda m: m.group(1) + "\n" + svg + "\n" + m.group(3), html)
    path.write_text(html, encoding="utf-8")
    print(f"{len(FIGS) - len(missing)} figures written" + (f", no marker for: {missing}" if missing else ""))

if __name__ == "__main__":
    main()
