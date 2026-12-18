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
# I. the hidden vector problem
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
    X, base = numberline(60, 740, y, 1, 17, [1, 5, 9, 13, 17])
    v = 12
    base += diamond(X(v), y - 34, 7) + L(X(v), y - 27, X(v), y - 8, "s-gold dash")
    base += T(X(v), y - 48, "hidden h", "mid t-gold it")

    def band(a, b):
        return R(X(a) - 6, y - 9, X(b) - X(a) + 12, 18, "f-even soft2", 9)

    def query(p, sign):
        s = f'<path d="M{X(p):.1f},{y+34:.1f} l-8,14 l16,0 Z" class="f-ink"/>'
        s += T(X(p), y + 68, f"query x = {num(p)}", "mid b")
        if sign > 0:
            s += A(X(p) + 16, y + 42, X(p) + 76, y + 42, "green", "w3") + T(X(p) + 92, y + 48, "+", "mid t-green b big")
        else:
            s += A(X(p) - 16, y + 42, X(p) - 76, y + 42, "odd", "w3") + T(X(p) - 92, y + 48, MINUS, "mid t-odd b big")
        return s

    cap = lambda s: T(60, 178, s, "t-muted")
    frames = [
        band(1, 17) + cap("h is one of the even integers of {1, \u2026, 17}"),
        band(1, 17) + query(9, +1) + cap("answer +: h is at least 9"),
        band(9, 17) + query(13, -1) + cap("answer \u2212: h is below 13"),
        band(9, 12) + query(11, +1) + cap("answer +: h is at least 11"),
        band(12, 12) + T(X(12), y + 68, "h = 12", "mid b t-green big") + cap("11 or 12, and h is even. Found after 3 queries: about log\u2082 M in general."),
    ]
    return figure(W, H, base, frames)

# the 2D instance used on several slides: the grid {1..17} x {1..11}, hidden h = (10, 6)
HID = (10, 6)

def gridplane():
    X = lambda v: 40 + v * 28
    Y = lambda v: 306 - v * 24
    s = ""
    for v in range(1, 18):
        s += L(X(v), Y(1), X(v), Y(11), "thin")
    for v in range(1, 12):
        s += L(X(1), Y(v), X(17), Y(v), "thin")
    for v in (1, 5, 9, 13, 17):
        s += T(X(v), Y(1) + 20, str(v), "mid sm t-muted")
    for v in (1, 6, 11):
        s += T(X(1) - 10, Y(v) + 5, str(v), "end sm t-muted")
    s += T(X(17) + 12, Y(1) + 5, "x\u2081", "it big") + T(X(1), Y(11) - 10, "x\u2082", "it big mid")
    return X, Y, s

def hidden(X, Y):
    return diamond(X(HID[0]), Y(HID[1]), 8) + T(X(HID[0]) + 11, Y(HID[1]) + 20, "h", "it b big t-gold")

def panel(lines, x=575, y0=40, dy=26):
    return "".join(T(x, y0 + k * dy, s, c) for k, (s, c) in enumerate(lines))

def fig_hidden():
    X, Y, base = gridplane()
    notes = {
        (15, 7): ["f\u2081 = \u2212 is promised", "f\u2082: anything"],
        (5, 9): ["f\u2081 = + is promised", "f\u2082: anything, although", "x\u2082 is too high as well"],
        (13, 3): ["a tie: both are promised", "f\u2081 = \u2212 and f\u2082 = +"],
        (10, 2): ["f\u2082 = + is promised", "f\u2081: anything, although", "x\u2081 = h\u2081"],
    }
    frames = []
    for p in notes:
        dist = [abs(p[0] - HID[0]), abs(p[1] - HID[1])]
        r = max(dist)
        px, py = X(p[0]), Y(p[1])
        body = R(X(HID[0] - r), Y(HID[1] + r), X(HID[0] + r) - X(HID[0] - r), Y(HID[1] - r) - Y(HID[1] + r), "f-even soft s-even w2")
        body += hidden(X, Y)
        for i in (0, 1):
            if dist[i] == r:
                sg = 1 if p[i] <= HID[i] else -1
                if i == 0:
                    body += A(px + 9 * sg, py, px + 58 * sg, py, "green", "w3")
                else:
                    body += A(px, py - 9 * sg, px, py - 52 * sg, "green", "w3")
            else:
                if i == 0:
                    body += L(px - 46, py, px + 46, py, "s-muted w2 dash") + T(px + 52, py + 6, "?", "t-muted b big")
                else:
                    body += L(px, py - 40, px, py + 40, "s-muted w2 dash") + T(px + 7, py - 28, "?", "t-muted b big")
        body += C(px, py, 6.5, "f-ink") + T(px + 9, py + 22, "x", "it b big")
        lines = [(f"x = ({p[0]}, {p[1]})", "b big"), (f"distances to h: {dist[0]} and {dist[1]}", "")]
        for k, s in enumerate(notes[p]):
            lines.append((s, "b t-green" if k == 0 else "t-muted"))
        frames.append(body + panel(lines, x=560, y0=90))
    return figure(800, 330, base, frames)

def fig_lie():
    X, Y, base = gridplane()
    base += hidden(X, Y)

    def interval(lo, hi, col="even"):
        return (R(X(1), Y(hi) - 8, X(17) - X(1), Y(lo) - Y(hi) + 16, f"f-{col} soft")
                + L(X(1), Y(hi) - 8, X(17), Y(hi) - 8, f"s-{col} dash") + L(X(1), Y(lo) + 8, X(17), Y(lo) + 8, f"s-{col} dash"))

    def q(x2):
        px, py = X(16), Y(x2)
        return (A(px - 9, py, px - 58, py, "green", "w3") + A(px, py + 9, px, py + 44, "odd", "w3")
                + T(px + 9, py + 34, MINUS, "t-odd b big") + C(px, py, 6.5, "f-ink"))

    steps = [(1, 11, None), (1, 11, 6), (1, 5, 3), (1, 2, 2), (1, 1, None)]
    texts = [
        ["Bisection on coordinate 2.", "Candidates for h\u2082: [1, 11]"],
        ["Query x = (16, 6).", "Distances: 6 and 0.", "The answer on coordinate 2", "is free. The oracle says \u2212."],
        ["We keep [1, 5].", "Query x = (16, 3).", "Distances: 6 and 3.", "Free again: \u2212."],
        ["We keep [1, 2].", "Query x = (16, 2).", "Distances: 6 and 4.", "\u2212."],
        ["We keep [1, 1].", "No even number is left.", "No promise was broken."],
    ]
    frames = []
    for k, (lo, hi, x2) in enumerate(steps):
        last = k == len(steps) - 1
        body = interval(lo, hi, "odd" if last else "even")
        if x2 is not None:
            body += q(x2)
        lines = [(s, ("b t-odd" if last and j == 1 else ("b" if j == 0 else ""))) for j, s in enumerate(texts[k])]
        frames.append(body + panel(lines, x=560, y0=90))
    return figure(800, 330, base, frames)

def fig_even():
    # frame 1: the trap on {1,2}^2
    px = {1: 250, 2: 390}
    py = {1: 185, 2: 55}
    trap = ""
    for a in (1, 2):
        for b in (1, 2):
            x, y = px[a], py[b]
            sx = 1 if a == 1 else -1
            sy = -1 if b == 1 else 1
            trap += A(x + 10 * sx, y, x + 52 * sx, y, "green", "w3") + A(x, y + 10 * sy, x, y + 46 * sy, "green", "w3")
            trap += C(x, y, 7, "f-ink")
            trap += T(x - 12 * sx, y - 12 * sy + 5, f"({a}, {b})", "sm b " + ("end" if a == 1 else ""))
    trap += L(312, 120, 328, 120, "s-muted w2") + L(320, 112, 320, 128, "s-muted w2") + T(320, 148, "(1.5, 1.5)", "mid sm t-muted")
    trap += panel([("The trap on {1, 2}\u1d3a", "b big"), ("+ at 1 and \u2212 at 2:", ""), ("every answer points", ""), ("to the centre.", ""),
                   ("It is honest for each of", "t-odd b"), ("the 2\u1d3a candidates.", "t-odd b")], x=500, y0=60, dy=27)

    # frames 2 and 3: within distance 1 of h
    X = lambda v: 220 + (v - 9) * 100
    Y = lambda v: 190 - (v - 5) * 70
    zoom = ""
    for v in (9, 10, 11):
        zoom += L(X(v), Y(5) + 16, X(v), Y(7) - 16, "thin") + T(X(v), Y(5) + 36, str(v), "mid sm t-muted")
    for v in (5, 6, 7):
        zoom += L(X(9) - 16, Y(v), X(11) + 16, Y(v), "thin") + T(X(9) - 26, Y(v) + 5, str(v), "end sm t-muted")
    for a in (9, 10, 11):
        for b in (5, 6, 7):
            zoom += C(X(a), Y(b), 3.5, "f-muted")
    zoom += diamond(X(10), Y(6), 9) + T(X(10) - 12, Y(6) + 24, "h", "it b big t-gold end")

    def at(p, lines):
        x, y = X(p[0]), Y(p[1])
        s = ""
        if p[0] != 10:
            s += A(x - 12, y, x - 78, y, "green", "w3")
        if p[1] != 6:
            s += A(x, y + 12, x, y + 54, "green", "w3")
        s += C(x, y, 7, "f-ink") + T(x + 12, y - 10, "x", "it b big")
        return s + panel(lines, x=500, y0=60, dy=27)

    frames = [
        trap,
        zoom + at((11, 7), [("x = (11, 7), within 1 of h", "b big"), ("Odd coordinates:", ""), ("the distance is exactly 1,", ""),
                            ("the largest one.", ""), ("The signs are honest.", "t-green b")]),
        zoom + at((11, 6), [("x = (11, 6), within 1 of h", "b big"), ("Even coordinate: x\u2082 = h\u2082.", ""), ("Odd coordinate: honest.", ""),
                            ("One query gives h.", "t-green b")]),
    ]
    return figure(800, 240, "", frames)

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

SUB = "\u2081\u2082\u2083\u2084\u2085\u2086\u2087\u2088"
GE, LE = "\u2265", "\u2264"

def bar(bx, zero, sc, k, v, c, w=44, dx=0):
    h = abs(v) * sc
    return R(bx(k) + dx, zero - h if v >= 0 else zero, w, max(h, 2), c, 2)

def fig_grid():
    y = 78
    X = lambda v: 400 + v * 27.5
    base = L(X(-12.5), y, X(12.5), y)
    for k in range(-12, 13):
        if k % 2:
            base += L(X(k), y - 4, X(k), y + 4)
        else:
            base += L(X(k), y - 9, X(k), y + 9, "s-gold w3")
    v = 0.7
    star = diamond(X(v), y - 22, 7) + L(X(v), y - 15, X(v), y, "s-gold dash") + T(X(v) + 12, y - 18, "v*\u1d62", "it b t-gold")
    base += L(X(-11), y + 22, X(-10), y + 22, "s-muted") + T(X(-10.5), y + 40, "\u03b4", "mid sm t-muted")
    hp = C(X(0), y, 8, "f-none s-ink w3") + T(X(0) - 6, y + 34, "h\u2032\u1d62", "end b it")
    band = R(X(v - 9.5), y - 9, X(v + 9.5) - X(v - 9.5), 18, "f-green soft2") + T(X(v + 4.6), y + 34, "accepted points lie in v*\u1d62 \u00b1 1/8", "mid t-green b")
    cap = lambda s, c="t-muted": T(400, 150, s, "mid " + c)
    frames = [
        star + cap("grid points z = (x \u2212 1)\u03b4. In gold: x even, the candidates for the hidden vector."),
        star + hp + cap("h: the even grid point nearest to v*. In every coordinate it is within \u03b4 of v*."),
        band + star + hp + cap("the test accepts h, and it accepts only points within 1/8 of v*", "t-green b"),
    ]
    return figure(800, 158, base, frames)

# --------------------------------------------------------------------------
# III. the algorithm
# --------------------------------------------------------------------------

def fig_bet():
    W, H, y = 800, 178, 96
    X, base = numberline(60, 740, y, 1, 17, [1, 5, 9, 13, 17])
    base += T(758, y - 12, "x\u1d62", "it big")
    band = lambda a, b, col: R(X(a), y - 10, X(b) - X(a), 20, f"f-{col} soft2")
    brk = lambda v, col: L(X(v), y - 16, X(v), y + 16, f"s-{col} w3")
    dot = lambda v: C(X(v), y, 6.5, "f-ink") + T(X(v), y + 48, f"x\u1d62 = {num(v)}", "mid b")
    top = lambda s, c="": T(400, 22, s, "mid b " + c)
    cap = lambda s, c="t-muted": T(400, 172, s, "mid " + c)
    plus = band(8, 17.4, "green") + brk(8, "green")
    minus = band(0.6, 12, "even") + brk(12, "even")
    frames = [
        plus + top("the bet (i, 8, +) claims   h\u1d62 \u2265 8", "t-green"),
        plus + dot(3) + A(X(3), y - 26, X(8) - 3, y - 26, "odd", "w3") + T(X(5.5), y - 36, "score 5", "mid t-odd b")
        + top("the bet (i, 8, +) claims   h\u1d62 \u2265 8", "t-green")
        + cap("score = a \u2212 x\u1d62 = 8 \u2212 3 = 5: for this bet, x is 5 steps too low", "t-odd"),
        minus + dot(15) + A(X(15), y - 26, X(12) + 3, y - 26, "odd", "w3") + T(X(13.5), y - 36, "score 3", "mid t-odd b")
        + top("the bet (i, 12, \u2212) claims   h\u1d62 \u2264 12", "t-even")
        + cap("score = x\u1d62 \u2212 a = 15 \u2212 12 = 3: for this bet, x is 3 steps too high", "t-odd"),
        band(8, 12, "green") + brk(8, "green") + brk(12, "even") + dot(10)
        + top("both bets:   8 \u2264 h\u1d62 \u2264 12")
        + cap("scores \u22122 and \u22122: neither bet objects to x", "t-green"),
        band(8, 12, "green") + brk(8, "green") + brk(12, "even") + diamond(X(8), y - 30, 7) + T(X(8), y - 44, "hidden h\u1d62", "mid t-gold it")
        + top("both bets:   8 \u2264 h\u1d62 \u2264 12")
        + cap("both claims are true. Only (i, 8, +) is correct: correct means a = h\u1d62.", "b"),
    ]
    return figure(W, H, base, frames)

BETTOR = [((1, +1), 8), ((2, -1), 6), ((3, +1), 4), ((1, -1), 14)]

def fig_bettor():
    ys = [52, 84, 116, 148]
    zero, sc = 530, 22
    name = lambda s, a: f"({s[0]}, {a}, {'+' if s[1] > 0 else MINUS})"
    claim = lambda s, a: f"h{SUB[s[0] - 1]} {GE if s[1] > 0 else LE} {a}"
    base = T(40, 20, "bet", "sm t-muted") + T(170, 20, "claim", "sm t-muted") + T(zero - 8, 20, "score at x", "end sm t-muted")
    for (s, a), y in zip(BETTOR, ys):
        base += T(40, y + 5, name(s, a), "b") + T(170, y + 5, claim(s, a), "")
    base += L(zero, 34, zero, 170, "ax")
    base += L(zero + sc, 30, zero + sc, 174, "s-gold w2 dash") + T(zero + sc + 6, 22, "\u03c4 = 1", "t-gold b sm")

    def frame(x, note, col="t-green"):
        sco = [s[1] * (a - x[s[0] - 1]) for s, a in BETTOR]
        m = max(sco)
        body = ""
        for k, yy in enumerate(ys):
            u = sco[k]
            hot = u == m and m >= 1
            c = "green" if hot else "muted"
            w = abs(u) * sc
            body += R(zero if u >= 0 else zero - w, yy - 10, max(w, 2), 20, f"f-{c} " + ("" if hot else "soft2"))
            body += T(zero + w + (10 if u else 30) if u >= 0 else zero - w - 10, yy + 5, num(u), ("b t-green" if hot else "t-muted") + ("" if u >= 0 else " end"))
        body += T(40, 204, f"x = ({x[0]}, {x[1]}, {x[2]})", "b")
        body += T(190, 204, note, "b " + col)
        return body

    frames = [
        frame((5, 7, 2), "largest score 3 > \u03c4: plays (1, 8, +). Wins if the feedback on coordinate 1 is +."),
        frame((9, 5, 4), "largest score 0 < \u03c4: passes. Payoff 0.", "t-muted"),
        frame((5, 9, 2), "two bets of score 3: plays both. Wins only if both win."),
        frame((7, 5, 4), "largest score 1 = \u03c4: plays, can lose, cannot win.", "t-odd"),
    ]
    return figure(800, 214, base, frames)

def fig_market():
    X = lambda v: 90 + 80 * v
    Y = lambda u: 232 - 25 * u
    base = L(X(0), Y(0), X(8) + 12, Y(0)) + L(X(0), Y(0), X(0), Y(8) - 8)
    for v in range(1, 9):
        base += L(X(v), Y(0) - 4, X(v), Y(0) + 4) + T(X(v), Y(0) + 22, str(v), "mid sm t-muted")
    for u in range(2, 9, 2):
        base += L(X(0) - 4, Y(u), X(0) + 4, Y(u)) + T(X(0) - 10, Y(u) + 5, str(u), "end sm t-muted")
    base += T(X(8) + 20, Y(0) + 5, "x", "it big")
    hinge = lambda pts, col, c="w2": poly([(X(a), Y(b)) for a, b in pts], f"s-{col} f-none {c}")
    a = hinge([(0, 5), (5, 0), (8, 0)], "even") + T(X(5.4), Y(8), "A: bet (1, 6, +)", "t-even b")
    b = hinge([(0, 0), (3, 0), (8, 5)], "odd") + T(X(5.4), Y(7.1), "B: bet (1, 2, \u2212)", "t-odd b")
    c = hinge([(0, 3), (3, 0), (8, 0)], "violet") + T(X(5.4), Y(6.2), "C: bet (1, 4, +)", "t-violet b")
    phi = hinge([(0, 8), (3, 2), (5, 2), (8, 5)], "ink", "w5") + T(X(1.3), Y(6.2), "\u03a6", "b big it")
    mn = L(X(3), Y(2), X(5), Y(2), "s-gold w5") + L(X(3), Y(2), X(3), Y(0), "s-gold dash") + L(X(5), Y(2), X(5), Y(0), "s-gold dash") \
        + T(X(4), Y(2) - 10, "minimum", "mid t-gold b")
    cap = lambda s: T(400, 278, s, "mid t-muted")
    frames = [
        a + cap("bettor A, threshold 1: score 6 \u2212 x, excess max(0, 5 \u2212 x). It wants x to go up."),
        a + b + cap("bettor B: score x \u2212 2, excess max(0, x \u2212 3). It wants x to go down."),
        a + b + c + cap("bettor C: score 4 \u2212 x, excess max(0, 3 \u2212 x)"),
        a + b + c + phi + cap("\u03a6 is the wealth-weighted sum (here all wealths are 1): convex, piecewise linear"),
        a + b + c + phi + mn + cap("at x = 4: A bets +, B bets \u2212, C passes. Whatever the answer, the total gain is 0."),
    ]
    return figure(800, 284, base, frames)

SCORES8 = [7, 5, 4, 2, -2, -4, -5, -7]

def fig_seen():
    zero, sc = 142, 14
    bx = lambda k: 120 + k * 78
    base = L(80, zero, 760, zero) + T(72, zero + 5, "0", "end sm t-muted")
    for k in range(8):
        base += T(bx(k) + 22, 276, "u" + SUB[k], "mid it")
    bar8 = lambda k, c: bar(bx, zero, sc, k, SCORES8[k], c)
    val = lambda k, c="t-muted": T(bx(k) + 22, zero - SCORES8[k] * sc - 7 if SCORES8[k] > 0 else zero - SCORES8[k] * sc + 17, num(SCORES8[k]), "mid sm b " + c)
    allb = "".join(bar8(k, "f-even soft2") + val(k) for k in range(8))
    top = bar8(0, "f-green") + val(0, "t-green") + T(bx(0) + 22, zero - 7 * sc - 24, "honest", "mid t-green b")
    rest = "".join(bar8(k, "f-muted soft2") + val(k) for k in range(1, 8))
    mine = "".join(C(bx(k) + 22, 292, 7, "f-violet") for k in (1, 2, 3, 4))
    played = bar8(1, "f-odd") + val(1, "t-odd") + T(bx(1) + 22, zero - 5 * sc - 24, "played", "mid t-odd b")
    cap = lambda s, c="t-muted": T(400, 320, s, "mid " + c)
    frames = [
        allb + cap("N = 4: the 8 signed coordinates, sorted by the score of their correct bet at x"),
        rest + top + cap("the oracle is honest at the largest score only"),
        rest + top + played + mine + cap("a bettor with these four correct bets plays the one of score 5. There the oracle may lie.", "t-violet b"),
    ]
    return figure(800, 326, base, frames)

def fig_extra():
    X, Y, base = gridplane()
    base += hidden(X, Y)
    t = 4
    sq = R(X(HID[0] - t), Y(HID[1] + t), X(HID[0] + t) - X(HID[0] - t), Y(HID[1] - t) - Y(HID[1] + t), "f-gold soft s-gold w2") \
        + T(X(HID[0] + t) - 6, Y(HID[1] - t) - 8, "within t = 4 of h", "end sm t-gold b")
    pt = lambda p, name, c="f-ink", dx=10, dy=-10: C(X(p[0]), Y(p[1]), 6.5, c) + T(X(p[0]) + dx, Y(p[1]) + dy, name, "it b big")

    def arrows(p, y, ok2):
        px, py = X(p[0]), Y(p[1])
        s = A(px + 9, py, px + 62, py, "green", "w3") + T(px + 70, py + 7, "+", "t-green b big")
        up = y[1] > p[1]
        col = "green" if ok2 else "odd"
        s += A(px, py + (-9 if up else 9), px, py + (-48 if up else 48), col, "w3")
        s += T(px - 10, py + (-34 if up else 44), "+" if up else MINUS, f"t-{col} b big end")
        return s

    x1, y1, x2, y2 = (3, 10), (12, 4), (3, 8), (12, 9)
    txt = lambda lines: panel([(s, "b big" if i == 0 else c) for i, (s, c) in enumerate(lines)], x=560, y0=90)
    frames = [
        pt(x1, "x") + txt([("x = (3, 10)", ""), ("distances to h: 7 and 4", ""), ("f(x) is honest on", "t-muted"), ("coordinate 1 only", "t-muted")]),
        sq + pt(x1, "x") + pt(y1, "y", "f-violet") + txt([("A gift: y = (12, 4)", ""), ("with \u2016y \u2212 h\u2016 \u2264 t = 4", "")]),
        sq + arrows(x1, y1, True) + pt(x1, "x") + pt(y1, "y", "f-violet")
        + txt([("Move from x towards y", ""), ("v\u2032 = (+, \u2212)", "b"), ("Both coordinates of x are at", ""), ("distance \u2265 t: both signs", ""), ("are correct.", "t-green b")]),
        sq + arrows(x2, y2, False) + pt(x2, "x") + pt(y2, "y", "f-violet")
        + txt([("Closer than t", ""), ("x = (3, 8),  y = (12, 9)", ""), ("Coordinate 2 is at distance", ""), ("2 < t: no promise there.", ""), ("Here v\u2032\u2082 = + is wrong.", "t-odd b")]),
    ]
    return figure(800, 330, base, frames)

def fig_round():
    node = lambda hot: R(40, 26, 300, 60, "f-card w2 " + ("s-gold" if hot else "s-muted"), 10) + T(190, 62, "call, depth j", "mid b")
    child = lambda hot: (f'<path d="M190,150 L80,262 L300,262 Z" class="f-card w2 {"s-gold" if hot else "s-muted"}"/>'
                         + T(190, 232, "child, depth j + 1", "mid b sm"))
    oracle = lambda hot: R(520, 178, 240, 56, "f-card w2 " + ("s-gold" if hot else "s-muted"), 10) + T(640, 212, "oracle f", "mid b")
    wy = 104
    lab = T(40, wy - 6, "wealth of one bettor (not to scale)", "sm t-muted")
    full = R(40, wy, 300, 18, "f-even soft2 s-even")
    kept = R(40, wy, 225, 18, "f-even soft2 s-even") + T(152, wy + 14, "(1 \u2212 c) w", "mid sm b")
    sent = R(265, wy, 75, 18, "f-gold soft2 s-gold") + T(302, wy + 14, "c w", "mid sm b")
    step = lambda k, s1, s2="", s3="": T(400, 52, f"{k}.", "b big t-gold") + T(424, 52, s1, "b big") + T(424, 78, s2, "") + T(424, 102, s3, "")
    frames = [
        node(True) + child(False) + oracle(False) + lab + full + step(1, "propose x", "a balanced point for the current wealth"),
        node(True) + child(False) + oracle(False) + lab + kept + sent + A(302, wy + 22, 232, 158, "gold", "w3")
        + step(2, "split the wealth", "the child gets the share c = 2\u207b\u00b9\u2074,", "and x joins its history"),
        node(False) + child(True) + oracle(False) + lab + kept + A(150, 150, 150, wy + 24, "gold", "w3") + T(142, 142, "y, w\u2032", "end b it")
        + step(3, "the child returns", "a point y and its final wealth w\u2032"),
        node(True) + child(False) + oracle(True) + lab + kept + A(340, 70, 518, 190, "ink", "w2") + T(446, 124, "y", "b it")
        + A(518, 216, 344, 86, "green", "w2") + T(396, 178, "f(y)", "b it t-green end")
        + step(4, "one oracle query, at y", "feedback at x: + if y\u1d62 > x\u1d62,", "\u2212 if y\u1d62 < x\u1d62, else f\u1d62(y)"),
        node(True) + child(False) + oracle(False) + lab
        + R(40, wy, 225, 18, "f-even soft2 s-even") + R(265, wy, 30, 18, "f-green soft2 s-green") + R(295, wy, 60, 18, "f-gold soft2 s-gold")
        + T(152, wy + 14, "(1 \u2212 c) w", "mid sm b") + T(280, wy + 36, "\u00d7(1 + g/16)", "mid sm b t-green") + T(325, wy + 14, "w\u2032", "mid sm b")
        + step(5, "settle the bets", "w \u2190 (1 \u2212 c)\u00b7w\u00b7(1 + g/16) + w\u2032", "g: the payoff, \u22121, 0 or +1"),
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
    star = lambda p: T(p[0] - 22, p[1] + 5, "query", "sm t-green b end")
    sub = lambda k, st: {f"{k}": st, **{f"{k}{j}": st for j in range(3)}}
    frames = [
        tree({"r": "on"}) + cap("main call: proposes x\u00b9", "sends a share of every wealth to its first child"),
        tree({"0": "on"}) + cap("child 1, history (x\u00b9): proposes x\u00b9\u00b9", "sends a share to a base case"),
        tree({"00": "on"}) + cap("base case, history (x\u00b9, x\u00b9\u00b9): returns the median of its history", "and the wealth, unchanged"),
        tree({"0": "on", "00": "done"}) + star(leaves[0][0]) + cap("child 1: queries the oracle at that point, settles the bets", "then proposes x\u00b9\u00b2"),
        tree({"00": "done", "01": "on"}) + cap("second base case, history (x\u00b9, x\u00b9\u00b2)"),
        tree({"00": "done", "01": "done", "02": "on"}) + cap("third base case, history (x\u00b9, x\u00b9\u00b3)"),
        tree({"r": "on", **sub(0, "done")}) + star(kids[0]) + cap("child 1 returns y\u00b9, the median of its three points", "main call: queries the oracle at y\u00b9, settles, proposes x\u00b2"),
        tree({**sub(0, "done"), **sub(1, "on")}) + cap("child 2: the same, with history (x\u00b2)"),
        tree({**sub(0, "done"), **sub(1, "done"), **sub(2, "on")}) + cap("child 3: the same, with history (x\u00b3)"),
        tree({"r": "done", **sub(0, "done"), **sub(1, "done"), **sub(2, "done")}) + cap("main call returns the median of y\u00b9, y\u00b2, y\u00b3", "one oracle query per round: 12 here"),
    ]
    return figure(800, 290, base, frames)

def fig_median():
    X = lambda v: 80 + v * 50
    Y = lambda v: 262 - v * 38
    inside, outside = [(2, 4), (5, 5), (6, 2)], [(8, 6), (1, 1)]
    h, t = (4, 3), 2
    base = L(X(0), Y(0), X(8.6), Y(0)) + L(X(0), Y(0), X(0), Y(6.5))
    for v in range(1, 9):
        base += L(X(v), Y(0) - 3, X(v), Y(0) + 3) + T(X(v), Y(0) + 20, str(v), "mid sm t-muted")
    for v in range(1, 7):
        base += L(X(0) - 3, Y(v), X(0) + 3, Y(v)) + T(X(0) - 9, Y(v) + 5, str(v), "end sm t-muted")
    dots = "".join(C(X(a), Y(b), 6, "f-ink") for a, b in inside + outside)
    med = (L(X(5), Y(0), X(5), Y(4), "s-violet dash") + L(X(0), Y(4), X(5), Y(4), "s-violet dash") + C(X(5), Y(4), 8, "f-violet")
           + T(X(5) - 12, Y(4) + 20, "median", "t-violet b end"))
    sq = R(X(h[0] - t), Y(h[1] + t), X(h[0] + t) - X(h[0] - t), Y(h[1] - t) - Y(h[1] + t), "f-gold soft s-gold w2") \
        + diamond(X(h[0]), Y(h[1]), 8) + T(X(h[0]) + 11, Y(h[1]) + 18, "h", "it b big t-gold")
    good = "".join(C(X(a), Y(b), 12, "f-none s-green w3") for a, b in inside)
    strip = R(X(h[0] - t), Y(6.5), X(h[0] + t) - X(h[0] - t), Y(0) - Y(6.5), "f-green soft")
    txt = lambda lines: panel([(s, "b big" if i == 0 else "big") for i, s in enumerate(lines)], x=540, y0=100, dy=30)
    frames = [
        dots + med + txt(["Five returned points.", "Coordinatewise median:", "(5, 4).", "Not one of the points."]),
        sq + dots + good + med + txt(["Target t = 2.", "Three of the five points", "are within t of h:", "a strict majority."]),
        strip + sq + dots + good + med + txt(["Coordinate 1:", "a majority lies in", "[h\u2081 \u2212 t, h\u2081 + t].", "So does the median."]),
    ]
    return figure(800, 296, base, frames)

# --------------------------------------------------------------------------
# IV. the analysis
# --------------------------------------------------------------------------

def fig_boost():
    x0, u = 60, 440
    fifth = 0.2
    sco = [4, 2, 1, -1, -2, -4]
    def row(y, masses, cols, h=30):
        s, x = "", x0
        for k, m in enumerate(masses):
            w = m * u
            s += R(x, y, w, h, cols[k] + " s-ink")
            if w > 26:
                s += T(x + w / 2, y + 20, "u" + SUB[k], "mid it")
            x += w
        return s
    m0 = [1 / 6] * 6
    m1 = [4 / 6, (fifth - 1 / 6) * 4 + (2 / 6 - fifth)] + [1 / 6] * 4
    m2 = [m / 1.6 for m in m1]
    plain = ["f-even soft"] * 6
    hot = ["f-gold soft2", "f-even soft"] + ["f-even soft"] * 4
    r1 = row(46, m0, plain)
    sur = "".join(T(x0 + (k + 0.5) * u / 6, 96, num(v), "mid sm t-muted") for k, v in enumerate(sco)) + T(x0 + u + 14, 96, "score at x", "sm t-muted")
    lab1 = T(x0 + u + 14, 66, "p: mass 1/6 each", "")
    br = (R(x0, 46, fifth * u, 30, "f-gold soft2") + L(x0 + fifth * u, 38, x0 + fifth * u, 84, "s-gold w3")
          + T(x0 + fifth * u + 6, 36, "top 1/5 of the mass", "t-gold b sm"))
    r2 = row(128, m1, hot) + T(x0, 122, "\u00d7 4 on the top 1/5", "t-gold b")
    r3 = row(204, m2, hot) + T(x0 + u + 14, 224, "\u00f7 8/5:  the child's p\u2032", "b")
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
    fifth = 0.2
    base = L(X(0), Y(-5.4), X(0), Y(4.8)) + L(X(0), Y(0), X(1) + 10, Y(0), "thin")
    base += T(X(0) - 8, Y(4.8) + 4, "score", "end sm t-muted") + T(X(1) + 14, Y(-5.4) + 4, "mass", "sm t-muted")
    base += L(X(0), Y(-5.4), X(1) + 10, Y(-5.4))
    for r, lab in ((0, "0"), (1, "1")):
        base += T(X(r), Y(-5.4) + 18, lab, "mid sm t-muted")
    base += L(X(fifth), Y(-5.4), X(fifth), Y(4.8), "s-gold dash") + T(X(fifth), Y(-5.4) + 18, "1/5", "mid t-gold b sm")
    for s in (4, 2, 0, -2, -4):
        base += T(X(0) - 8, Y(s) + 5, num(s), "end sm t-muted")
    def stairs(sco, above):
        s = ""
        for k, v in enumerate(sco):
            a, b = k / 6, (k + 1) / 6
            col = "f-odd soft2 s-odd" if v > above else "f-even soft s-even"
            s += R(X(a), min(Y(v), Y(0)), X(b) - X(a), abs(Y(v) - Y(0)) or 2, col)
            s += T((X(a) + X(b)) / 2, Y(v) - 6 if v >= 0 else Y(v) + 16, "u" + SUB[k], "mid it sm")
        return s
    thr = lambda v, col, name, c="w3": L(X(0), Y(v), X(1) + 10, Y(v), f"s-{col} {c}") + T(X(1) + 16, Y(v) + 5, name, f"t-{col} b it")
    txt = lambda lines, c="": panel([(s, "b big " + c if i == 0 else "") for i, s in enumerate(lines)], x=645, y0=56, dy=25)
    light, heavy = [4, 1, 0, 0, -1, -4], [4, 2, 1, -1, -2, -4]
    frames = [
        stairs(light, 1) + thr(1, "ink", "t = 1") + txt(["Light", "mass above t:", "1/6 \u2264 1/5.", "The child keeps t."]),
        stairs(heavy, 1) + thr(1, "ink", "t = 1") + txt(["Heavy", "mass above t:", "2/6 > 1/5.", "Choose a pivot."], "t-odd"),
        stairs(heavy, 1) + thr(1, "ink", "t = 1") + thr(4, "muted", "4", "w2 dash") + C(X(1 / 12), Y(4), 6, "f-muted")
        + txt(["Not u\u2081", "mass at or above", "it: 1/6 < 3/16.", "Too little."], "t-muted"),
        stairs(heavy, 1) + thr(1, "ink", "t = 1") + thr(2, "violet", "t\u2032 = 2") + C(X(3 / 12), Y(2), 6, "f-violet")
        + txt(["Pivot u\u2082", "above it: 1/6 < 1/5.", "at or above it:", "2/6 \u2265 3/16.", "Child target 2."], "t-violet"),
    ]
    return figure(800, 270, base, frames)

def fig_fourbets():
    zero, sc = 200, 190
    bx = lambda k: 110 + (k - 1) * 112
    base = L(80, zero, 650, zero) + T(72, zero + 5, "0", "end sm t-muted")
    base += L(80, zero - sc / 2, 650, zero - sc / 2, "s-odd dash") + T(72, zero - sc / 2 + 5, "1/2", "end t-odd b sm")
    for k in range(1, 6):
        base += T(bx(k) + 32, zero + 22, f"{k} bet" + ("s" if k > 1 else ""), "mid sm t-muted")
    base += panel([("chance that one", "sm t-muted"), ("of the k bets has", "sm t-muted"), ("score \u2265 t\u2032:", "sm t-muted"), ("1 \u2212 (13/16)\u1d4f", "b")], x=668, y0=40, dy=22)
    def b(k, c, tc="t-ink"):
        v = 1 - (13 / 16) ** k
        return R(bx(k), zero - v * sc, 64, v * sc, c, 2) + T(bx(k) + 32, zero - v * sc + 22, f"{v:.2f}", "mid b " + tc)
    cap = lambda s, c="t-muted": T(400, 248, s, "mid " + c)
    low = lambda ks: "".join(b(k, "f-muted soft2") for k in ks)
    frames = [
        b(1, "f-even soft2", "t-ink") + cap("one correct bet drawn from p: its score is \u2265 t\u2032 with probability \u2265 3/16"),
        low([1, 2, 3]) + cap("with 1, 2 or 3 bets, the bettor wins less than half of the time"),
        low([1, 2, 3]) + b(4, "f-green", "t-card") + cap("four bets: 1 \u2212 (13/16)\u2074 > 0.56. Four is the smallest number above 1/2.", "t-green b"),
        low([1, 2, 3]) + b(4, "f-green", "t-card") + b(5, "f-muted soft") + cap("five would win more often. But the number of bets is an exponent of the running time."),
    ]
    return figure(800, 256, base, frames)

def fig_mass():
    ops = ["N", "N", "N", "N", "B", "B", "B", "B", "B"]
    vals = [1 / 6]
    for o in ops:
        vals.append(vals[-1] * (2.5 if o == "B" else 0.625))
    zero, sc = 176, 60
    bx = lambda k: 96 + k * 68
    base = L(80, zero, 780, zero) + L(80, zero - sc, 780, zero - sc, "s-odd dash") + T(74, zero - sc + 5, "1", "end t-odd b")
    base += T(74, zero + 5, "0", "end sm t-muted") + T(40, 24, "mass p(u) of the signed coordinate u", "sm t-muted")
    for k in range(10):
        base += T(bx(k) + 22, zero + 36, f"depth {k}", "mid sm t-muted")
    frames = []
    for n in (0, 4, 5, 6, 7, 8, 9):
        body = ""
        for k in range(n + 1):
            v = vals[k]
            bad = (k == 9)
            col = "f-odd" if bad else ("f-gold soft2" if k and ops[k - 1] == "B" else "f-even soft2")
            body += R(bx(k), zero - v * sc, 44, max(v * sc, 2), col, 2)
            body += T(bx(k) + 22, zero - v * sc - 7, f"{v:.2f}", "mid sm b" + (" t-odd" if bad else ""))
            if k:
                body += T(bx(k) + 22, zero + 18, "\u00d7 5/2" if ops[k - 1] == "B" else "\u00d7 5/8", "mid sm " + ("t-gold b" if ops[k - 1] == "B" else "t-muted"))
        if n == 0:
            body += T(430, 240, "N = 3, D = 9: every signed coordinate starts with mass 1/6", "mid t-muted")
        elif n == 4:
            body += T(430, 240, "not boosted at 4 of the 9 levels: this is the worst order", "mid t-muted")
        elif n < 9:
            body += T(430, 240, "boosted at the 5 other levels, that is more than D/2", "mid t-muted")
        else:
            body += T(430, 240, "mass 2.48 > 1: impossible. So no base case fails.", "mid t-odd b")
        frames.append(body)
    return figure(800, 248, base, frames)

def fig_deepest():
    kinds = "HLHHLHLHL"
    bx = lambda k: 70 + k * 76
    base = T(40, 24, "the T rounds of the call (here T = 9)", "sm t-muted")
    def boxes(col):
        s = ""
        for k, kd in enumerate(kinds):
            c = {"plain": "f-card s-green w2", "kind": ("f-gold soft2 s-gold w2" if kd == "H" else "f-even soft s-even w2")}[col]
            s += R(bx(k), 36, 60, 34, c, 6)
            s += T(bx(k) + 30, 58, "child ok" if col == "plain" else ("heavy" if kd == "H" else "light"), "mid sm b")
        return s
    y0 = 206
    pts, y = [(bx(0), y0)], y0
    for k, kd in enumerate(kinds):
        y += -18 if kd == "H" else 3
        pts.append((bx(k) + 68, y))
    chart = L(bx(0), y0, bx(8) + 76, y0, "thin") + L(bx(0), y0 + 8, bx(0), 92) + poly(pts, "s-green f-none w5")
    chart += T(bx(0) + 10, 104, "expected log-wealth of a correct bettor", "sm t-muted") + T(bx(0) - 8, y0 + 5, "0", "end sm t-muted")
    chart += T(pts[-1][0], pts[-1][1] - 14, "more than T (ln(1 \u2212 c) + 1/512)", "end t-green b")
    cap = lambda s, c="t-muted": T(400, 240, s, "mid " + c)
    frames = [
        boxes("plain") + cap("the deepest failed call: every child succeeds"),
        boxes("kind") + cap("it failed. By the median lemma, more than half of its rounds are heavy."),
        boxes("kind") + chart + cap("each heavy round: more than +1/256. Each round: ln(1 \u2212 c), almost nothing. It grows with T.", "t-green b"),
    ]
    return figure(800, 248, base, frames)

def fig_twin():
    box = lambda y, hot, title: R(30, y, 356, 96, "f-card w2 " + ("s-gold" if hot else "s-muted"), 10) + T(46, y + 24, title, "b")
    def rows(y, a, ca, b, cb):
        return T(46, y + 52, a, ca) + T(46, y + 78, b, cb)
    link = A(208, 122, 208, 148, "muted", "w2")
    par = "parent call, depth j, target t"
    chi = "child call, target t\u2032 > t"
    B_par = "B: four correct bets, threshold t"
    T_par = "B\u2032: same bets, rule (j, pivot bet): asleep"
    B_chi = "B: threshold t"
    T_chi = "B\u2032: awake, threshold t\u2032"
    txt = lambda lines, c="": panel([(s, "b big " + c if i == 0 else "") for i, s in enumerate(lines)], x=416, y0=60, dy=27)
    frames = [
        box(22, True, par) + box(152, False, chi) + link + rows(22, B_par, "t-odd b", T_par, "t-muted") + rows(152, B_chi, "t-muted", T_chi, "t-muted")
        + txt(["B loses at the parent", "The child returned a bad point.", "The kept wealth of B is", "multiplied by 15/16."], "t-odd"),
        box(22, False, par) + box(152, True, chi) + link + rows(22, B_par, "", T_par, "t-muted") + rows(152, B_chi, "t-muted", T_chi, "t-muted")
        + txt(["The child failed", "So it made some correct", "bettors rich: those whose", "threshold is its target t\u2032."]),
        box(22, False, par) + box(152, True, chi) + link + rows(22, B_par, "", T_par, "t-muted") + rows(152, B_chi, "t-odd b", T_chi, "t-muted")
        + txt(["The snag", "B has threshold t, not t\u2032.", "The money goes to", "somebody else."], "t-odd"),
        box(22, False, par) + box(152, True, chi) + link + rows(22, B_par, "", T_par, "t-violet b") + rows(152, B_chi, "t-muted", T_chi, "t-green b")
        + txt(["The twin", "B\u2032 wakes up in the child with", "threshold max(1, score of", "the pivot bet at x) = t\u2032.", "B\u2032 gets rich, and the proof", "follows B\u2032 from here on."], "t-violet"),
    ]
    return figure(800, 262, "", frames)

PALETTE = ["#1d5fd1", "#cf3a2f", "#1b7f4b", "#b86e00", "#7446d8", "#0e8a8a", "#c2410c", "#64748b",
           "#be185d", "#4d7c0f", "#1e3a8a", "#92400e", "#6d28d9", "#0f766e", "#9f1239", "#475569"]

def fig_cells():
    y = 112
    X = lambda a: 110 + (a - 2) * 42
    vals = list(range(2, 17, 2))
    base = L(X(1), y, X(17), y, "thin") + T(X(17) + 8, y + 5, "a", "it big")
    for a in vals:
        base += T(X(a), y + 34, str(a), "mid sm t-muted")
    sgn = lambda v: (v > 0) - (v < 0)

    def draw(props, names=False):
        s, cells = "", {}
        for a in vals:
            key = tuple(sgn(a - x - 1) for x in props)
            idx = cells.setdefault(key, len(cells))
            s += f'<circle cx="{X(a):.1f}" cy="{y:.1f}" r="10" fill="{PALETTE[idx % len(PALETTE)]}"/>'
        for j, x in enumerate(props):
            last = j == len(props) - 1
            c = "gold" if last else "muted"
            s += L(X(x + 1), y - 44, X(x + 1), y + 18, f"s-{c} w2 dash")
            s += f'<path d="M{X(x):.1f},{y-52:.1f} l-7,-12 l14,0 Z" class="f-{c}"/>'
            s += T(X(x), y - 70, f"x\u1d62 = {x}", f"mid sm b t-{c}")
        if names:
            x = props[-1]
            s += T(X(x + 1) - 16, y + 60, "pass: a \u2212 x\u1d62 < 1", "end sm b") + T(X(x + 1), y + 80, "tie", "mid sm b")
            s += T(X(x + 1) + 16, y + 60, "play: a \u2212 x\u1d62 > 1", "sm b")
        return s, len(cells)

    cap = lambda s, c="t-muted": T(400, 214, s, "mid " + c)
    d0, _ = draw([])
    d1, n1 = draw([5], names=True)
    d2, n2 = draw([5, 9])
    d3, n3 = draw([5, 9, 2])
    frames = [
        d0 + cap("one dot per bettor (i, a, +). At the start they all have wealth 1: one class."),
        d1 + cap(f"after a proposal with x\u1d62 = 5: {n1} classes. In a class, everybody gets the same update."),
        d2 + cap(f"x\u1d62 = 9: those who passed or tied before pass again. Only the play class is split: {n2} classes."),
        d3 + cap(f"x\u1d62 = 2: only the old pass class is split: {n3} classes. At most 2T + 1 after T rounds.", "b"),
    ]
    return figure(800, 222, base, frames)

def sup(s):
    """'n^{161} (d+1)^{5}' -> tspans with raised exponents"""
    return re.sub(r"\^\{(.*?)\}", lambda m: f'<tspan dy="-7" font-size="12">{m.group(1)}</tspan><tspan dy="7">\u200a</tspan>', s)

def hbars(rows, scale, W=800, x0=250):
    H = 16 + 38 * len(rows)
    s = ""
    for k, (name, v, col, lab) in enumerate(rows):
        y = 10 + k * 38
        s += T(x0 - 12, y + 19, name, "end b")
        s += R(x0, y, max(v * scale, 3), 26, f"f-{col} soft2 s-{col}", 4)
        s += T(x0 + v * scale + 10, y + 19, sup(lab), f"b t-{col}")
    return figure(W, H, s)

def fig_exp_total():
    return hbars([("this talk, bit operations", 1295, "muted", "exponent 1295"),
                  ("Comin, tuned constants", 159, "gold", "n^{159} (d+1)^{4}"),
                  ("Hajiaghayi\u2013Mittal search", 40, "green", "n^{40} (d+1)")], 0.3)

FIGS = {
    "bisection": fig_bisection, "hidden": fig_hidden, "lie": fig_lie, "even": fig_even,
    "arena": fig_arena, "stopping": fig_stopping,
    "contraction": fig_contraction, "keyfact": fig_keyfact, "liar": fig_liar, "grid": fig_grid,
    "bet": fig_bet, "bettor": fig_bettor, "market": fig_market, "seen": fig_seen, "extra": fig_extra,
    "round": fig_round, "tree": fig_tree, "median": fig_median, "boost": fig_boost,
    "lightheavy": fig_lightheavy, "fourbets": fig_fourbets, "mass": fig_mass, "deepest": fig_deepest,
    "twin": fig_twin, "cells": fig_cells, "exp-total": fig_exp_total,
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
