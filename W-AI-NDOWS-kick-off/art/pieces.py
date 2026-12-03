"""The artworks of the W-AI-NDOWS kick-off deck. Run:

    uv run --no-project --with numpy --with pillow python art/pieces.py [name ...]

Same visual language as the 2026-11-10 LaBRI deck (engine.py is a copy):
light on ink, transparent backgrounds, every piece 2400 x 1654 px (the
900 x 620 slide at 2.67x). Points that HTML labels must sit on are written to
art/anchors.json, as fractions of the image.
"""

import json
import os
import sys
import time
from pathlib import Path

import numpy as np

from engine import (Canvas, CurlNoise, col, finish, gblur, lerp, nebula,
                    vignette)

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "img"
PREV = Path(os.environ.get("ART_PREVIEW", "/tmp/art_preview"))
W, H = 2400, 1654
ANCHOR_FILE = Path(__file__).resolve().parent / "anchors.json"


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------

def save(light, name, **kw):
    OUT.mkdir(exist_ok=True)
    PREV.mkdir(exist_ok=True, parents=True)
    kw.setdefault("alpha", True)
    finish(light, OUT / f"{name}.webp", preview=PREV / f"{name}.jpg", **kw)


def anchor(key, value):
    data = json.loads(ANCHOR_FILE.read_text()) if ANCHOR_FILE.exists() else {}
    data[key] = value
    ANCHOR_FILE.write_text(json.dumps(data, indent=1))


def smooth(t):
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2 * t)


def gradient3(t, a, b, c):
    t = np.clip(t, 0, 1)
    lo = lerp(a, b, np.clip(t * 2, 0, 1))
    hi = lerp(b, c, np.clip(t * 2 - 1, 0, 1))
    return np.where((t < 0.5)[..., None], lo, hi)


def grid_uv(w=W, h=H):
    return (np.arange(w, dtype=np.float32)[None, :],
            np.arange(h, dtype=np.float32)[:, None])


def seg_dist(p0, p1, w=W, h=H):
    u, v = grid_uv(w, h)
    (x0, y0), (x1, y1) = p0, p1
    dx, dy = x1 - x0, y1 - y0
    L2 = dx * dx + dy * dy + 1e-9
    t = np.clip(((u - x0) * dx + (v - y0) * dy) / L2, 0, 1)
    return np.hypot(u - (x0 + t * dx), v - (y0 + t * dy)), t


def line_light(pts, width=2.0, halo=14.0, k_halo=0.18):
    """Mono layer: a crisp glowing polyline (for frames and axes)."""
    out = np.zeros((H, W), np.float32)
    for p0, p1 in zip(pts[:-1], pts[1:]):
        d, _ = seg_dist(p0, p1)
        out = np.maximum(out, np.exp(-(d / width) ** 2) + k_halo * np.exp(-(d / halo) ** 2))
    return out


def layer(mono, rgb):
    return mono[None].astype(np.float32) * np.asarray(rgb, np.float32)[:, None, None]


def stars(cv, x, y, r, rgb, k=48):
    x = np.repeat(np.asarray(x, float), k)
    y = np.repeat(np.asarray(y, float), k)
    rr = np.repeat(np.asarray(r, float), k)
    rgb = np.asarray(rgb, float)
    if rgb.ndim == 1:
        rgb = np.broadcast_to(rgb, (len(x) // k, 3))
    e = np.repeat(rgb, k, axis=0) * (rr * rr * 6.0 / k)[:, None]
    off = cv.rng.normal(size=(len(x), 2)) * rr[:, None]
    cv.splat(x + off[:, 0], y + off[:, 1], e)


def orb(cx, cy, rgb, core=7.0, halo=70.0, k=1.0, spikes=0.0):
    u, v = grid_uv()
    d = np.hypot(u - cx, v - cy)
    m = np.exp(-(d / core) ** 2) * 3.0 + np.exp(-(d / halo) ** 2) * 0.35
    m += np.exp(-(d / (halo * 3)) ** 2) * 0.08
    if spikes:
        m += 0.8 * (np.exp(-((v - cy) / 1.4) ** 2) * np.exp(-np.abs(u - cx) / spikes) +
                    np.exp(-((u - cx) / 1.4) ** 2) * np.exp(-np.abs(v - cy) / (spikes * 0.7)))
    return layer(m * k, rgb)


def catmull(P, k=60):
    P = np.asarray(P, float)
    P = np.vstack([P[0], P, P[-1]])
    out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        t = np.linspace(0, 1, k, endpoint=False)[:, None]
        out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t ** 2 +
                          (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    out.append(P[-2][None])
    return np.vstack(out)


def bundle(cv, path, rgb, n=120, spread=18.0, k=0.02, wobble=6.0, taper=None):
    """Many faint strands around a path: the basic 'stream of light'."""
    path = np.asarray(path, float)
    d = np.gradient(path, axis=0)
    nrm = np.stack([-d[:, 1], d[:, 0]], 1) / (np.hypot(d[:, 0], d[:, 1])[:, None] + 1e-9)
    t = np.linspace(0, 1, len(path))
    env = np.ones_like(t) if taper is None else taper(t)
    rgb = np.asarray(rgb, float)
    for _ in range(n):
        o = cv.rng.normal() * spread
        ph, f = cv.rng.uniform(0, 6.3), cv.rng.uniform(3, 9)
        off = (o + wobble * np.sin(f * np.pi * t + ph)) * env
        c = rgb
        cv.polyline(path + nrm * off[:, None], c * k * cv.rng.lognormal(0, 0.4))


def window_frame(x0, y0, x1, y1, mull=(1, 1), width=2.2):
    """Mono layer: a window frame with mullions."""
    out = line_light([(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)], width=width)
    for i in range(1, mull[0] + 1):
        x = x0 + (x1 - x0) * i / (mull[0] + 1)
        out = np.maximum(out, 0.8 * line_light([(x, y0), (x, y1)], width=width * 0.8))
    for j in range(1, mull[1] + 1):
        y = y0 + (y1 - y0) * j / (mull[1] + 1)
        out = np.maximum(out, 0.8 * line_light([(x0, y), (x1, y)], width=width * 0.8))
    return out


def rect_mask(x0, y0, x1, y1, soft=3.0):
    u, v = grid_uv()
    m = (smooth((u - x0) / soft) * smooth((x1 - u) / soft) *
         smooth((v - y0) / soft) * smooth((y1 - v) / soft))
    return m.astype(np.float32)


def dust(cv, n=900, k=0.25, box=(0, 0, 1, 1)):
    rng = cv.rng
    x = rng.uniform(box[0], box[2], n) * W
    y = rng.uniform(box[1], box[3], n) * H
    tint = lerp(col("ivory"), col("cyan"), rng.random(n))
    stars(cv, x, y, rng.uniform(0.6, 1.5, n), tint * rng.lognormal(-1.3, 0.7, n)[:, None] * k)


# ---------------------------------------------------------------------------
# small light "icons": a nanoparticle cluster, a pane, a house
# ---------------------------------------------------------------------------

def icon_particles(cv, cx, cy, s, c1="violet", c2="teal", n=26):
    rng = cv.rng
    a = rng.uniform(0, 2 * np.pi, n)
    r = s * np.sqrt(rng.uniform(0, 1, n))
    x, y = cx + r * np.cos(a), cy + r * np.sin(a)
    for xi, yi in zip(x, y):
        rr = rng.uniform(0.10, 0.18) * s
        th = np.linspace(0, 2 * np.pi, 80)
        ring = np.stack([xi + rr * np.cos(th), yi + rr * np.sin(th)], 1)
        cv.polyline(ring, lerp(col(c1), col(c2), rng.random()) * 0.5)
        cv.dot(xi, yi, rr * 0.5, lerp(col(c1), col(c2), rng.random()) * 0.35)


def icon_house(cx, cy, s):
    p = [(cx - s, cy + s * 0.8), (cx - s, cy - s * 0.15), (cx, cy - s), (cx + s, cy - s * 0.15),
         (cx + s, cy + s * 0.8), (cx - s, cy + s * 0.8)]
    out = line_light(p, width=2.0)
    out = np.maximum(out, 0.9 * window_frame(cx - s * 0.55, cy - s * 0.05, cx - s * 0.05, cy + s * 0.45,
                                            width=1.6))
    out = np.maximum(out, 0.9 * window_frame(cx + s * 0.15, cy - s * 0.05, cx + s * 0.65, cy + s * 0.45,
                                            width=1.6))
    return out


# ---------------------------------------------------------------------------
# 1. Title: a window, sunlight through it; the infrared is caught by the glass
# ---------------------------------------------------------------------------

def sun_through_window(seed, rect, d, name, vis_len=0.55, n=1100, ir_frac=0.38, extra=None,
                       mull=(1, 1), exposure=1.25):
    cv = Canvas(W, H, seed=seed)
    rng = cv.rng
    x0, y0, x1, y1 = [rect[0] * W, rect[1] * H, rect[2] * W, rect[3] * H]
    d = np.asarray(d, float) / np.hypot(*d)
    ir = rng.random(n) < ir_frac
    px = rng.uniform(x0, x1, n)
    py = rng.uniform(y0, y1, n)
    L_in = 1.4 * W
    for i in range(n):
        p = np.array([px[i], py[i]])
        t_in = np.linspace(-L_in, 0, 260)
        seg_in = p[None] + t_in[:, None] * d[None]
        wob = rng.uniform(1, 4) * np.sin(t_in / rng.uniform(80, 200) + rng.uniform(0, 6))
        seg_in = seg_in + np.array([-d[1], d[0]])[None] * wob[:, None]
        if ir[i]:
            c = lerp(col("coral"), col("amber"), rng.random()) * 0.032
            fade = smooth((t_in + L_in) / (0.5 * L_in))[:, None]
            cv.polyline(seg_in, c[None] * fade * rng.lognormal(0, 0.4))
        else:
            t_out = np.linspace(0, vis_len * W * rng.uniform(0.5, 1.0), 200)
            seg = np.vstack([seg_in, p[None] + t_out[1:, None] * d[None]])
            tt = np.concatenate([t_in, t_out[1:]])
            fade = np.where(tt < 0, smooth((tt + L_in) / (0.5 * L_in)),
                            np.exp(-tt / (0.25 * W)))[:, None]
            c = lerp(col("gold"), col("ivory"), rng.random() * 0.7) * 0.030
            cv.polyline(seg, c[None] * fade * rng.lognormal(0, 0.4))
    light = cv.image()
    m = rect_mask(x0, y0, x1, y1)
    u, v = grid_uv()
    # the glass is tinted (electrochromic) and warm where it absorbs infrared
    glass = 0.03 + 0.035 * ((u - x0) / (x1 - x0))
    light += layer(m * glass, col("teal"))
    light += layer(m * 0.05 * np.exp(-((v - y0) / (0.5 * (y1 - y0))) ** 2), col("amber"))
    # reflections: two diagonal streaks
    for off, k in ((0.25, 0.08), (0.42, 0.05)):
        s = (u - x0) / (x1 - x0) + (v - y0) / (y1 - y0) * 0.6 - off - 0.3
        light += layer(m * k * np.exp(-(s / 0.03) ** 2), col("ivory"))
    light += layer(window_frame(x0, y0, x1, y1, mull=mull), col("ivory", 0.9))
    # electricity: sparks along the bottom of the frame flowing to the right
    sp = Canvas(W, H, seed=seed + 1)
    xs = rng.uniform(x0, x1, 220)
    stars(sp, xs, y1 + rng.normal(0, 3, 220), rng.uniform(0.8, 2.2, 220),
          col("teal") * rng.lognormal(-0.3, 0.6, 220)[:, None])
    light += sp.image() * 0.9
    if extra is not None:
        light += extra
    light += nebula(W, H, rng, [col("blue"), col("violet")], strength=0.012)
    save(light, name, exposure=exposure)
    return (x0 / W, y0 / H, x1 / W, y1 / H)


def title():
    r = sun_through_window(3, (0.62, 0.14, 0.86, 0.80), (-0.62, 0.78), "title", mull=(1, 2))
    anchor("title_window", r)


# ---------------------------------------------------------------------------
# 2. The bet: a solar window, side view. Visible passes, infrared is stopped
#    and turned into electricity.
# ---------------------------------------------------------------------------

def spectrum():
    cv = Canvas(W, H, seed=21)
    rng = cv.rng
    gx, gy0, gy1 = 0.64 * W, 0.12 * H, 0.84 * H
    sun = np.array([1.02 * W, 0.20 * H])
    n = 900
    for i in range(n):
        ty = rng.uniform(gy0 + 20, gy1 - 20)
        hit = np.array([gx, ty])
        d = hit - sun
        d /= np.hypot(*d)
        t = np.linspace(0, np.hypot(*(hit - sun)), 220)
        seg = sun[None] + t[:, None] * d[None]
        band = rng.random()
        if band < 0.4:  # infrared: absorbed in the glass
            c = lerp(col("coral"), col("amber"), rng.random()) * 0.03
            cv.polyline(seg, c * rng.lognormal(0, 0.4))
        else:  # visible: goes through, into the room
            t2 = np.linspace(0, rng.uniform(0.12, 0.26) * W, 120)
            seg2 = hit[None] + t2[:, None] * d[None]
            c = gradient3(np.full(1, band), col("violet"), col("gold"), col("ivory"))[0] * 0.028
            cv.polyline(seg, c * rng.lognormal(0, 0.4))
            fade = np.exp(-t2 / (0.12 * W))[:, None]
            cv.polyline(seg2, c[None] * fade * rng.lognormal(0, 0.4))
    # electricity: a current running down the glass to a node
    node = np.array([gx, 0.93 * H])
    path = catmull([(gx, 0.30 * H), (gx, 0.6 * H), (gx, 0.86 * H), node], k=80)
    bundle(cv, path, col("teal"), n=70, spread=3, k=0.03, wobble=2)
    light = cv.image()
    # the glass slab
    m = rect_mask(gx - 16, gy0, gx + 16, gy1, soft=4)
    light += layer(m * 0.35, col("teal"))
    light += layer(line_light([(gx - 16, gy0), (gx - 16, gy1)], width=1.6) +
                   line_light([(gx + 16, gy0), (gx + 16, gy1)], width=1.6), col("ivory", 0.8))
    light += orb(*node, col("teal"), core=8, halo=60, k=1.1)
    light += orb(*sun, col("gold"), core=40, halo=200, k=0.8)
    anchor("spectrum", {"glass": [gx / W, gy0 / H], "node": [node[0] / W, node[1] / H],
                        "room": [0.52, 0.66], "ir": [0.80, 0.34], "vis": [0.80, 0.70]})
    light += nebula(W, H, rng, [col("blue"), col("violet")], strength=0.01)
    save(light, "spectrum", exposure=1.25)


# ---------------------------------------------------------------------------
# 3. The chain: materials, devices, building, and the AI thread through them
# ---------------------------------------------------------------------------

def chain():
    cv = Canvas(W, H, seed=31)
    rng = cv.rng
    nodes = [(0.20 * W, 0.62 * H), (0.50 * W, 0.62 * H), (0.80 * W, 0.62 * H)]
    s = 0.075 * W
    icon_particles(cv, nodes[0][0], nodes[0][1], s * 0.85)
    # the AI thread: weaves through the three nodes, then returns above them
    X = np.linspace(0.04 * W, 0.96 * W, 1500)
    Y = 0.62 * H + 0.16 * H * np.sin((X - nodes[0][0]) / (nodes[1][0] - nodes[0][0]) * np.pi)
    fwd = np.stack([X, Y], 1)
    bundle(cv, fwd, col("gold"), n=140, spread=6, k=0.016, wobble=5,
           taper=lambda t: 0.4 + 0.6 * np.sin(np.pi * t))
    back = catmull([(0.92 * W, 0.50 * H), (0.80 * W, 0.30 * H), (0.50 * W, 0.26 * H),
                    (0.20 * W, 0.30 * H), (0.08 * W, 0.50 * H)], k=200)
    bundle(cv, back, col("gold", 0.8), n=90, spread=5, k=0.010, wobble=4,
           taper=lambda t: np.sin(np.pi * t) ** 0.8)
    light = cv.image()
    # pane icon
    px, py = nodes[1]
    light += layer(rect_mask(px - s * 0.6, py - s * 0.8, px + s * 0.6, py + s * 0.8) * 0.12, col("teal"))
    light += layer(window_frame(px - s * 0.6, py - s * 0.8, px + s * 0.6, py + s * 0.8, width=1.9),
                   col("cyan", 0.95))
    light += layer(icon_house(nodes[2][0], nodes[2][1], s * 0.85), col("coral", 0.95))
    for (x, y), c in zip(nodes, ("violet", "cyan", "coral")):
        light += orb(x, y, col(c), core=1, halo=170, k=0.5)
    anchor("chain", {"nodes": [[x / W, y / H] for x, y in nodes], "ai": [0.50, 0.26], "r": s / H})
    dust(cv := Canvas(W, H, seed=32), n=500, k=0.4)
    light += cv.image()
    light += nebula(W, H, rng, [col("blue"), col("violet")], strength=0.01)
    save(light, "chain", exposure=1.25, vig=vignette(W, H, inner=0.72, outer=0.99))


# ---------------------------------------------------------------------------
# 4. My background: a game tree, one strategy lit in gold
# ---------------------------------------------------------------------------

def tree():
    cv = Canvas(W, H, seed=41)
    rng = cv.rng
    root = np.array([0.72 * W, 0.10 * H])
    depth = 6
    levels = [[(root, True)]]
    edges = []
    for dpt in range(1, depth + 1):
        nxt = []
        y = root[1] + dpt * 0.135 * H
        parents = levels[-1]
        for p, gold in parents:
            k = 3 if dpt < 4 else 2
            spread = 0.16 * W / (1.85 ** (dpt - 1))
            pick = rng.integers(k)
            for j in range(k):
                x = p[0] + (j - (k - 1) / 2) * spread + rng.normal() * 6
                q = np.array([x, y])
                g = gold and j == pick
                edges.append((p, q, g, dpt))
                nxt.append((q, g))
        levels.append(nxt)
    gold_nodes = []
    for p, q, g, dpt in edges:
        path = catmull([p, p + (q - p) * [0.15, 0.5], q], k=60)
        if g:
            bundle(cv, path, col("gold"), n=40, spread=2.0, k=0.035, wobble=1.5)
            gold_nodes.append(q)
        else:
            fade = 1.0 / (1 + 0.25 * dpt)
            c = lerp(col("teal"), col("violet"), dpt / depth)
            bundle(cv, path, c, n=14, spread=1.5, k=0.016 * fade, wobble=1.0)
    light = cv.image()
    sp = Canvas(W, H, seed=42)
    for lv in levels[1:]:
        for q, g in lv:
            if not g:
                sp.dot(q[0], q[1], 2.2, col("ivory") * 0.5)
    light += sp.image()
    for q in [root] + gold_nodes:
        light += orb(q[0], q[1], col("gold"), core=4, halo=26, k=0.6)
    light += nebula(W, H, rng, [col("blue"), col("violet")], strength=0.012)
    save(light, "tree", exposure=1.2)


# ---------------------------------------------------------------------------
# 5. The design space: millions of recipes, a handful of experiments
# ---------------------------------------------------------------------------

def space():
    cv = Canvas(W, H, seed=51)
    rng = cv.rng
    cx, cy, R = 0.70 * W, 0.52 * H, 0.40 * H
    # six axes of the recipe: projected high-dimensional space
    ang = np.deg2rad(np.array([-90, -30, 30, 90, 150, 210]) + 8)
    axes = np.stack([np.cos(ang), np.sin(ang)], 1)
    # cloud: random combinations of the axes (a projection of a 6-d cube)
    n = 60000
    coef = rng.uniform(-1, 1, (n, 6)) ** 3
    P = coef @ axes * R * 0.62
    x, y = cx + P[:, 0], cy + P[:, 1]
    t = rng.random(n)
    c = lerp(col("violet"), col("cyan"), t) * 0.5
    cv.splat(x, y, c)
    cv.splat(x + rng.normal(0, 0.6, n), y + rng.normal(0, 0.6, n), c * 0.5)
    light = cv.image()
    lines = np.zeros((H, W), np.float32)
    tips = []
    for a in axes:
        tip = (cx + a[0] * R, cy + a[1] * R)
        tips.append([tip[0] / W, tip[1] / H])
        lines = np.maximum(lines, line_light([(cx, cy), tip], width=1.2, halo=8, k_halo=0.1))
    light += layer(lines * 0.55, col("ivory"))
    # a few measured samples
    m = 14
    idx = rng.choice(n, m, replace=False)
    for i in idx:
        light += orb(x[i], y[i], col("gold"), core=3.5, halo=22, k=0.7)
    anchor("space", {"center": [cx / W, cy / H], "tips": tips})
    light += nebula(W, H, rng, [col("blue"), col("violet")], strength=0.012)
    save(light, "space", exposure=1.15)


# ---------------------------------------------------------------------------
# 6. The active learning loop: model -> choice -> synthesis -> measurement
# ---------------------------------------------------------------------------

def loop():
    cv = Canvas(W, H, seed=61)
    rng = cv.rng
    cx, cy, R = 0.69 * W, 0.53 * H, 0.32 * H
    th = np.linspace(-np.pi / 2, 1.5 * np.pi, 2400)
    ring = np.stack([cx + R * np.cos(th), cy + R * np.sin(th)], 1)
    stations = [("model", "gold", -90), ("choice", "coral", 0), ("lab", "violet", 90), ("measure", "teal", 180)]
    cols = np.zeros((len(th), 3))
    deg = (np.rad2deg(th) + 90) % 360  # 0 at the top, clockwise
    keys = np.array([0, 90, 180, 270, 360])
    cl = [col(s[1]) for s in stations] + [col(stations[0][1])]
    for k in range(4):
        sel = (deg >= keys[k]) & (deg < keys[k + 1])
        tt = ((deg[sel] - keys[k]) / 90)[:, None]
        cols[sel] = cl[k] * (1 - tt) + cl[k + 1] * tt
    nrm = np.stack([np.cos(th), np.sin(th)], 1)
    for _ in range(240):
        o = rng.normal() * 9 + 3 * np.sin(rng.uniform(3, 9) * th + rng.uniform(0, 6))
        cv.polyline(ring + nrm * o[:, None], cols * 0.018 * rng.lognormal(0, 0.4))
    # arrowheads: short chevrons along the ring, every 90 degrees between stations
    light = cv.image()
    pos = {}
    for name, c, dg in stations:
        a = np.deg2rad(dg)
        x, y = cx + R * np.cos(a), cy + R * np.sin(a)
        light += orb(x, y, col(c), core=9, halo=70, k=1.0)
        pos[name] = [x / W, y / H]
    for dg in (45, 135, 225, 315):
        a = np.deg2rad(dg)
        x, y = cx + R * np.cos(a), cy + R * np.sin(a)
        tx, ty = -np.sin(a), np.cos(a)  # clockwise tangent
        nx, ny = np.cos(a), np.sin(a)
        s = 22
        tip = (x + tx * s, y + ty * s)
        chev = line_light([(x - tx * s + nx * s, y - ty * s + ny * s), tip,
                           (x - tx * s - nx * s, y - ty * s - ny * s)], width=2.0)
        light += layer(chev * 0.8, col("ivory"))
    anchor("loop", {"center": [cx / W, cy / H], "r": R / H, **pos})
    light += nebula(W, H, rng, [col("blue"), col("violet")], strength=0.012)
    save(light, "loop", exposure=1.2)


# ---------------------------------------------------------------------------
# 7. Several objectives: the Pareto front
# ---------------------------------------------------------------------------

def pareto():
    cv = Canvas(W, H, seed=71)
    rng = cv.rng
    ox, oy = 0.47 * W, 0.86 * H  # origin of the plot
    sx, sy = 0.47 * W, 0.70 * H  # extent
    def to_px(a, b):
        return ox + a * sx, oy - b * sy
    # the front: a quarter-circle-like convex curve
    ph = np.linspace(0.02, np.pi / 2 - 0.02, 600)
    fa, fb = 0.92 * np.cos(ph) ** 0.7, 0.88 * np.sin(ph) ** 0.7
    n = 520
    pp = rng.uniform(0.04, np.pi / 2 - 0.04, n)
    rr = rng.beta(2.2, 1.2, n) * 0.96
    a = 0.92 * np.cos(pp) ** 0.7 * rr
    b = 0.88 * np.sin(pp) ** 0.7 * rr
    X, Y = to_px(a, b)
    q = rr ** 3
    stars(cv, X, Y, 1.6 + 2.6 * q, lerp(col("violet"), col("cyan"), q) * (0.25 + 0.7 * q)[:, None])
    FX, FY = to_px(fa, fb)
    bundle(cv, np.stack([FX, FY], 1), col("gold"), n=110, spread=5, k=0.02, wobble=3,
           taper=lambda t: 0.3 + 0.7 * np.sin(np.pi * t))
    light = cv.image()
    axes = line_light([(ox, oy - sy * 1.02), (ox, oy), (ox + sx * 1.02, oy)], width=1.3, halo=8, k_halo=0.1)
    light += layer(axes * 0.55, col("ivory"))
    for t in (0.18, 0.42, 0.66, 0.86):
        i = int(t * (len(ph) - 1))
        light += orb(FX[i], FY[i], col("gold"), core=4, halo=30, k=0.8)
    anchor("pareto", {"origin": [ox / W, oy / H], "xend": [(ox + sx) / W, oy / H],
                      "ytop": [ox / W, (oy - sy) / H], "front": [float(FX[300] / W), float(FY[300] / H)]})
    light += nebula(W, H, rng, [col("blue"), col("violet")], strength=0.012)
    save(light, "pareto", exposure=1.2)


# ---------------------------------------------------------------------------
# 8. Physics as a prior: plasmon resonances shifting with doping
# ---------------------------------------------------------------------------

def plasmon():
    cv = Canvas(W, H, seed=81)
    rng = cv.rng
    ox, oy = 0.45 * W, 0.84 * H
    sx, sy = 0.50 * W, 0.58 * H
    lam = np.linspace(0, 1, 1600)  # 400 nm .. 2600 nm
    vis_end = (800 - 400) / 2200
    k = 6
    for i in range(k):
        c0 = 0.38 + 0.08 * i  # resonance position grows with wavelength as doping drops
        w = 0.10 + 0.012 * i
        amp = 0.95 - 0.09 * i
        prof = amp / (1 + ((lam - c0) / w) ** 2) * smooth((lam - 0.05) / 0.12)
        X, Y = ox + lam * sx, oy - prof * sy
        c = gradient3(np.full(1, i / (k - 1)), col("gold"), col("coral"), col("violet"))[0]
        bundle(cv, np.stack([X, Y], 1), c, n=60, spread=2.0, k=0.022, wobble=1.2)
    light = cv.image()
    u, v = grid_uv()
    band = rect_mask(ox, oy - sy * 1.05, ox + vis_end * sx, oy, soft=6)
    light += layer(band * 0.05, col("ivory"))
    axes = line_light([(ox, oy - sy * 1.05), (ox, oy), (ox + sx * 1.02, oy)], width=1.3, halo=8, k_halo=0.1)
    light += layer(axes * 0.55, col("ivory"))
    # an arrow above the peaks: the resonance moves when the doping changes
    arr = catmull([(ox + 0.66 * sx, oy - 0.98 * sy), (ox + 0.52 * sx, oy - 1.03 * sy),
                   (ox + 0.40 * sx, oy - 1.00 * sy)], k=60)
    light += layer(line_light(arr, width=1.6) * 0.8, col("ivory"))
    tip = arr[-1]
    light += layer(line_light([tip + [18, -12], tip, tip + [18, 12]], width=1.6) * 0.8, col("ivory"))
    anchor("plasmon", {"origin": [ox / W, oy / H], "vis": [(ox + vis_end * sx * 0.5) / W, (oy - sy * 1.05) / H],
                       "nir": [(ox + 0.7 * sx) / W, oy / H], "arrow": [(ox + 0.53 * sx) / W, (oy - 1.03 * sy) / H]})
    light += nebula(W, H, rng, [col("blue"), col("violet")], strength=0.012)
    save(light, "plasmon", exposure=1.2)


# ---------------------------------------------------------------------------
# 9. Reading the literature: pages flowing into a table
# ---------------------------------------------------------------------------

def papers():
    cv = Canvas(W, H, seed=91)
    rng = cv.rng
    light = np.zeros((3, H, W), np.float32)
    pages = []
    for i in range(7):
        x = 0.47 * W + rng.normal(0, 0.012 * W) + i * 0.004 * W
        y = 0.20 * H + i * 0.095 * H
        pages.append((x, y))
    pw, ph = 0.075 * W, 0.105 * H
    lines = np.zeros((H, W), np.float32)
    for x, y in pages:
        lines = np.maximum(lines, 0.7 * line_light([(x, y), (x + pw, y), (x + pw, y + ph), (x, y + ph), (x, y)],
                                                   width=1.4, halo=10, k_halo=0.12))
        for j in range(5):
            yy = y + ph * (0.2 + 0.15 * j)
            L = pw * rng.uniform(0.5, 0.8)
            lines = np.maximum(lines, 0.35 * line_light([(x + pw * 0.12, yy), (x + pw * 0.12 + L, yy)], width=1.0,
                                                        halo=4, k_halo=0.05))
    light += layer(lines, col("ivory"))
    # the table
    tx0, ty0, tx1, ty1 = 0.74 * W, 0.24 * H, 0.95 * W, 0.80 * H
    rows, cols_ = 9, 4
    grid = line_light([(tx0, ty0), (tx1, ty0), (tx1, ty1), (tx0, ty1), (tx0, ty0)], width=1.5)
    for i in range(1, rows):
        y = ty0 + (ty1 - ty0) * i / rows
        grid = np.maximum(grid, 0.5 * line_light([(tx0, y), (tx1, y)], width=1.0, halo=5, k_halo=0.05))
    for j in range(1, cols_):
        x = tx0 + (tx1 - tx0) * j / cols_
        grid = np.maximum(grid, 0.5 * line_light([(x, ty0), (x, ty1)], width=1.0, halo=5, k_halo=0.05))
    light += layer(grid, col("teal", 0.9))
    cells = np.zeros((H, W), np.float32)
    for i in range(rows):
        for j in range(cols_):
            if rng.random() < 0.7:
                x = tx0 + (tx1 - tx0) * (j + 0.5) / cols_
                y = ty0 + (ty1 - ty0) * (i + 0.5) / rows
                cells += rect_mask(x - 0.018 * W, y - 0.006 * H, x + 0.018 * W, y + 0.006 * H, soft=3) * \
                    rng.uniform(0.25, 0.6)
    light += layer(cells, col("gold"))
    # streams from the pages to the rows
    for x, y in pages:
        for _ in range(3):
            i = rng.integers(rows)
            target = (tx0 - 6, ty0 + (ty1 - ty0) * (i + 0.5) / rows)
            start = (x + pw + 8, y + ph * rng.uniform(0.2, 0.8))
            mid = ((start[0] + target[0]) / 2, (start[1] + target[1]) / 2 + rng.normal(0, 30))
            path = catmull([start, mid, target], k=120)
            bundle(cv, path, lerp(col("violet"), col("gold"), np.linspace(0, 1, len(path))),
                   n=18, spread=2.5, k=0.022, wobble=2)
    light += cv.image()
    anchor("papers", {"pages": [pages[0][0] / W, pages[0][1] / H], "table": [tx0 / W, ty0 / H, tx1 / W, ty1 / H]})
    light += nebula(W, H, rng, [col("blue"), col("violet")], strength=0.012)
    save(light, "papers", exposure=1.2)


# ---------------------------------------------------------------------------
# 10. A day in front of the window: sun, clouds, and the tint that follows
# ---------------------------------------------------------------------------

def day():
    cv = Canvas(W, H, seed=101)
    rng = cv.rng
    x0, x1 = 0.44 * W, 0.97 * W
    base = 0.62 * H
    X = np.linspace(x0, x1, 1600)
    t = (X - x0) / (x1 - x0)
    sunh = np.sin(np.pi * t)
    Y = base - 0.42 * H * sunh
    bundle(cv, np.stack([X, Y], 1), lerp(col("amber"), col("gold"), sunh), n=60, spread=2.5,
           k=0.016, wobble=1.5, taper=lambda s: 0.3 + 0.7 * np.sin(np.pi * s))
    # irradiance with passing clouds
    clouds = 1 - 0.55 * np.exp(-((t - 0.58) / 0.05) ** 2) - 0.35 * np.exp(-((t - 0.33) / 0.035) ** 2)
    irr = sunh ** 1.3 * clouds
    # tint: follows the irradiance, smoothed and anticipating a little
    tint = np.convolve(np.pad(irr, 120, mode="edge"), np.ones(241) / 241, mode="valid")
    tint = np.roll(tint, -40)
    ybot = 0.90 * H
    yi = ybot - 0.20 * H * irr
    yt = ybot - 0.20 * H * tint
    bundle(cv, np.stack([X, yi], 1), col("coral"), n=40, spread=1.6, k=0.014, wobble=1)
    bundle(cv, np.stack([X, yt], 1), col("teal"), n=70, spread=2.2, k=0.022, wobble=1.2)
    light = cv.image()
    # the sun at one moment of the day, and clouds as soft grey glows
    i = int(0.30 * len(X))
    light += orb(X[i], Y[i], col("gold"), core=16, halo=110, k=0.9, spikes=160)
    u, v = grid_uv()
    for tc, s in ((0.58, 1.0), (0.33, 0.7)):
        xc = x0 + tc * (x1 - x0)
        yc = base - 0.42 * H * np.sin(np.pi * tc) - 0.06 * H
        g = np.exp(-((u - xc) / (0.06 * W * s)) ** 2 - ((v - yc) / (0.03 * H * s)) ** 2)
        light += layer(g * 0.10, col("ivory"))
    ax = line_light([(x0, ybot), (x1, ybot)], width=1.2, halo=6, k_halo=0.1)
    light += layer(ax * 0.5, col("ivory"))
    anchor("day", {"irr": [float(X[int(0.47 * len(X))] / W), float(yi[int(0.47 * len(X))] / H)],
                   "tint": [float(X[int(0.86 * len(X))] / W), float(yt[int(0.86 * len(X))] / H)],
                   "axis": [x0 / W, ybot / H, x1 / W]})
    light += nebula(W, H, rng, [col("blue"), col("violet")], strength=0.012)
    save(light, "day", exposure=1.2)


# ---------------------------------------------------------------------------
# 11. Learning safely: trajectories kept inside the comfort corridor
# ---------------------------------------------------------------------------

def shield():
    cv = Canvas(W, H, seed=111)
    rng = cv.rng
    x0, x1 = 0.45 * W, 0.98 * W
    X = np.linspace(x0, x1, 1400)
    t = (X - x0) / (x1 - x0)
    mid = 0.52 * H + 0.05 * H * np.sin(2 * np.pi * t * 1.2 + 0.4)
    half = 0.16 * H
    lo, hi = mid - half, mid + half
    for i in range(150):
        y = mid[0] + rng.normal() * 0.05 * H
        ys = np.empty_like(X)
        v = 0.0
        hit = np.zeros_like(X)
        for j in range(len(X)):
            v += rng.normal() * 0.9 - 0.004 * v
            v *= 0.995
            y += v * 0.6
            # the shield: when the next state would leave the corridor, push back
            if y < lo[j] + 6:
                y = lo[j] + 6; v = abs(v) * 0.3; hit[j] = 1
            if y > hi[j] - 6:
                y = hi[j] - 6; v = -abs(v) * 0.3; hit[j] = 1
            ys[j] = y
        c = np.where(hit[:, None] > 0, col("coral")[None], col("teal")[None])
        c = gblur(c.T[:, None, :], 6)[:, 0, :].T
        fade = (0.25 + 0.75 * smooth(t / 0.15))[:, None]
        cv.polyline(np.stack([X, ys], 1), c * fade * 0.022 * rng.lognormal(0, 0.4))
    light = cv.image()
    for edge in (lo, hi):
        e = line_light(np.stack([X, edge], 1)[::40], width=1.8, halo=12, k_halo=0.2)
        light += layer(e * 0.8, col("coral"))
    anchor("shield", {"lo": [0.80, float(np.interp(0.80 * W, X, lo) / H)],
                      "hi": [0.80, float(np.interp(0.80 * W, X, hi) / H)]})
    light += nebula(W, H, rng, [col("blue"), col("violet")], strength=0.012)
    save(light, "shield", exposure=1.25)


# ---------------------------------------------------------------------------
# 12. Co-design: nanoparticle -> window -> building, and targets back
# ---------------------------------------------------------------------------

def scales():
    cv = Canvas(W, H, seed=121)
    rng = cv.rng
    a, b, c = (0.52 * W, 0.56 * H), (0.70 * W, 0.56 * H), (0.88 * W, 0.56 * H)
    icon_particles(cv, a[0], a[1], 0.045 * W)
    fwd = catmull([(a[0], a[1] + 0.22 * H), (b[0], b[1] + 0.29 * H), (c[0], c[1] + 0.22 * H)], k=300)
    bundle(cv, fwd, col("gold"), n=110, spread=6, k=0.02, wobble=4, taper=lambda t: np.sin(np.pi * t) ** 0.6)
    back = catmull([(c[0], c[1] - 0.16 * H), (b[0], b[1] - 0.30 * H), (a[0], a[1] - 0.16 * H)], k=300)
    bundle(cv, back, col("teal"), n=110, spread=6, k=0.02, wobble=4, taper=lambda t: np.sin(np.pi * t) ** 0.6)
    light = cv.image()
    s = 0.06 * W
    light += layer(rect_mask(b[0] - s * 0.6, b[1] - s * 0.8, b[0] + s * 0.6, b[1] + s * 0.8) * 0.12, col("teal"))
    light += layer(window_frame(b[0] - s * 0.6, b[1] - s * 0.8, b[0] + s * 0.6, b[1] + s * 0.8, width=1.9),
                   col("cyan", 0.95))
    light += layer(icon_house(c[0], c[1], s * 0.9), col("coral", 0.95))
    for p, cc in ((fwd[-1], "gold"), (back[-1], "teal")):
        light += orb(p[0], p[1], col(cc), core=5, halo=40, k=0.8)
    anchor("scales", {"a": [a[0] / W, a[1] / H], "b": [b[0] / W, b[1] / H], "c": [c[0] / W, c[1] / H],
                      "fwd": [b[0] / W, (b[1] + 0.29 * H) / H], "back": [b[0] / W, (b[1] - 0.30 * H) / H]})
    light += nebula(W, H, rng, [col("blue"), col("violet")], strength=0.012)
    save(light, "scales", exposure=1.25)


# ---------------------------------------------------------------------------
# 13. Three AI questions: three strands, braided into one beam
# ---------------------------------------------------------------------------

def braid():
    cv = Canvas(W, H, seed=131)
    rng = cv.rng
    cy = 0.54 * H
    A = 0.12 * H
    X = np.linspace(0.44 * W, 1.02 * W, 4000)
    om = 2 * np.pi / (0.26 * W)
    env = smooth((X - 0.46 * W) / (0.20 * W))
    fadein = smooth((X - 0.44 * W) / (0.08 * W))
    starts = []
    for kk, cname in enumerate(("violet", "gold", "teal")):
        ph = 2 * np.pi * kk / 3
        y = cy + A * np.sin(om * X + ph) * env + (kk - 1) * 0.13 * H * (1 - env)
        z = np.sin(2 * (om * X + ph))
        depth = 0.35 + 0.65 * (z + 1) / 2
        for _ in range(150):
            off = rng.normal() * 0.02 * H * (0.6 + 0.4 * env)
            wob = rng.uniform(2, 7) * np.sin(om * X * rng.uniform(2, 5) + rng.uniform(0, 6.3))
            cv.polyline(np.stack([X, y + off + wob], 1),
                        col(cname)[None] * (depth * fadein * 0.022 * rng.lognormal(0, 0.4))[:, None])
        starts.append([float(X[0] / W), float(y[0] / H)])
    light = cv.image()
    anchor("braid", starts)
    light += nebula(W, H, rng, [col("blue"), col("violet")], strength=0.01)
    save(light, "braid", exposure=1.2)


# ---------------------------------------------------------------------------
# 14. The timeline: four lanes of light across four years
# ---------------------------------------------------------------------------

def lanes():
    cv = Canvas(W, H, seed=141)
    rng = cv.rng
    X = np.linspace(0.02 * W, 0.98 * W, 2000)
    for i, c in enumerate(("violet", "cyan", "coral", "gold")):
        y = (0.36 + 0.13 * i) * H + 6 * np.sin(X / 300 + i)
        bundle(cv, np.stack([X, y], 1), col(c), n=50, spread=5, k=0.012, wobble=3,
               taper=lambda t: np.sin(np.pi * t) ** 0.5)
    light = cv.image()
    light += nebula(W, H, rng, [col("blue"), col("violet")], strength=0.012)
    save(light, "lanes", exposure=1.1, vig=vignette(W, H, inner=0.7, outer=0.99))


# ---------------------------------------------------------------------------
# 15. The consortium: four labs, people around them, links between them
# ---------------------------------------------------------------------------

def network():
    cv = Canvas(W, H, seed=151)
    rng = cv.rng
    hubs = {"labri": ((0.60 * W, 0.30 * H), "gold"), "icmcb": ((0.86 * W, 0.34 * H), "violet"),
            "ims": ((0.62 * W, 0.78 * H), "cyan"), "i2m": ((0.88 * W, 0.76 * H), "coral")}
    keys = list(hubs)
    for i in range(4):
        for j in range(i + 1, 4):
            p, ci = hubs[keys[i]]
            q, cj = hubs[keys[j]]
            m = ((p[0] + q[0]) / 2 + rng.normal(0, 25), (p[1] + q[1]) / 2 + rng.normal(0, 25))
            path = catmull([p, m, q], k=200)
            cc = lerp(col(ci), col(cj), np.linspace(0, 1, len(path)))
            bundle(cv, path, cc, n=40, spread=4, k=0.012, wobble=3)
    sat = Canvas(W, H, seed=152)
    for key, (p, c) in hubs.items():
        for _ in range(6):
            a = rng.uniform(0, 2 * np.pi)
            r = rng.uniform(0.06, 0.10) * H
            q = (p[0] + r * np.cos(a) * 1.3, p[1] + r * np.sin(a))
            bundle(cv, np.linspace(p, q, 60), col(c), n=8, spread=1, k=0.012, wobble=0.5)
            sat.dot(q[0], q[1], 3.0, col(c) * 0.9)
    light = cv.image() + sat.image()
    for key, (p, c) in hubs.items():
        light += orb(p[0], p[1], col(c), core=9, halo=80, k=1.1)
    anchor("network", {k: [p[0] / W, p[1] / H] for k, (p, c) in hubs.items()})
    light += nebula(W, H, rng, [col("blue"), col("violet")], strength=0.012)
    save(light, "network", exposure=1.2)


# ---------------------------------------------------------------------------
# 16. Finale: the window again, at sunrise
# ---------------------------------------------------------------------------

def finale():
    r = sun_through_window(161, (0.60, 0.20, 0.82, 0.78), (-0.85, 0.52), "finale", mull=(1, 1),
                           vis_len=0.7, n=1000, ir_frac=0.33,
                           extra=orb(0.985 * W, 0.16 * H, col("gold"), core=30, halo=170, k=0.9, spikes=260))
    anchor("finale_window", r)


# ---------------------------------------------------------------------------
# The global backdrop (positions in canvas units, must match index.html)
# ---------------------------------------------------------------------------

BD_RECT = (-2700, -3200, 13400, 7600)   # x0, y0, width, height
BD_K = 0.3
BD_TITLE, BD_FINALE = (4100, -1350), (4100, 2550)
BD_SECTIONS = [((500, 360), "teal", "cyan"), ((2900, 720), "violet", "blue"),
               ((5300, 360), "coral", "amber"), ((7700, 360), "cyan", "teal")]


def backdrop():
    x0, y0, bw, bh = BD_RECT
    Wb, Hb = int(bw * BD_K), int(bh * BD_K)
    cv = Canvas(Wb, Hb, seed=2026)
    rng = cv.rng
    P = lambda p: ((p[0] - x0) * BD_K, (p[1] - y0) * BD_K)
    u = np.arange(Wb, dtype=np.float32)[None, :]
    v = np.arange(Hb, dtype=np.float32)[:, None]
    glow = np.zeros((3, Hb, Wb), np.float32)

    def blob(c, sx, sy, rgb, k):
        cx, cy = P(c)
        g = np.exp(-((u - cx) / (sx * BD_K)) ** 2 - ((v - cy) / (sy * BD_K)) ** 2)
        glow[:] += g[None] * rgb[:, None, None] * k

    for (c, c1, c2) in BD_SECTIONS:
        blob(c, 1400, 1100, col(c1), 0.10)
        blob((c[0] + 350, c[1] - 300), 700, 520, col(c2), 0.05)
    blob(BD_TITLE, 1400, 520, col("gold"), 0.045)
    blob(BD_FINALE, 1400, 520, col("gold"), 0.045)

    top = np.array([BD_TITLE[0], BD_TITLE[1] + 520.0])
    bot = np.array([BD_FINALE[0], BD_FINALE[1] - 520.0])
    for k, (c, c1, _) in enumerate(BD_SECTIONS):
        c = np.array(c, float)
        side = c[0] - BD_TITLE[0]
        ctrl = np.array([top, c + [-side * 0.12, -1050], c, c + [-side * 0.12, 1150], bot])
        path = catmull(ctrl, k=220)
        d = np.gradient(path, axis=0)
        nrm = np.stack([-d[:, 1], d[:, 0]], 1) / (np.hypot(d[:, 0], d[:, 1])[:, None] + 1e-9)
        t = np.linspace(0, 1, len(path))
        spread = 110 + 460 * np.sin(np.pi * t) ** 1.2
        w = np.clip(np.abs(t - 0.5) * 2.6 - 0.3, 0, 1)[:, None]
        colour = col(c1) * (1 - w) + col("gold") * w
        for i in range(220):
            o = rng.normal() * 0.5
            ph, f = rng.uniform(0, 6.3), rng.uniform(5, 11)
            off = spread * (o + 0.10 * np.sin(f * np.pi * t + ph))
            pts = path + nrm * off[:, None]
            pp = np.stack(P(pts.T), 1)
            cv.polyline(pp, colour * 0.020 * rng.lognormal(0, 0.5))
    light = cv.image()
    st = Canvas(Wb, Hb, seed=7)
    n = 3000
    sx, sy = rng.uniform(0, Wb, n), rng.uniform(0, Hb, n)
    tint = lerp(col("ivory"), col("cyan"), rng.random(n))
    stars(st, sx, sy, rng.uniform(0.6, 1.6, n), tint * rng.lognormal(-1.2, 0.8, n)[:, None])
    light += st.image() * 0.8
    light += glow
    finish(light, OUT / "backdrop.webp", exposure=1.0, bloom=(0.4, 0.5),
           vig=vignette(Wb, Hb, inner=0.45, outer=0.97), grain=0.0, quality=86,
           preview=PREV / "backdrop.jpg")


PIECES = {f.__name__: f for f in [title, spectrum, chain, tree, space, loop, pareto, plasmon,
                                  papers, day, shield, scales, braid, lanes, network, finale,
                                  backdrop]}

if __name__ == "__main__":
    for nm in sys.argv[1:] or list(PIECES):
        t0 = time.time()
        PIECES[nm]()
        print(f"{nm}: {time.time() - t0:.1f}s", flush=True)
