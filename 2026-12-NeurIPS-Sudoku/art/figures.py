"""
Inline SVG figures of the deck: small Sudoku grids and three charts redrawn
from the paper (Kniazev & Fijalkow, NeurIPS 2026) in the colours of the deck.

    python3 art/figures.py        (from the deck folder, or anywhere)

Each figure is written into index.html between <!--svg:NAME--> and
<!--/svg:NAME-->. Colours and fonts come from css/style.css (.chart, .sgrid).

Data:
  - PROBES and PATCH are read off Fig. 1 of the paper (two decimals).
  - COSINE is copied from the printed values of the cosine figure
    (digit 3, cell R7C4, layer 6).
  - GRID is the running example of the course (Wikipedia grid).
"""
import re
from pathlib import Path

DECK = Path(__file__).resolve().parent.parent
HTML = DECK / "index.html"

GRID = "530070000600195000098000060800060003400803001700020006060000280000419005000080079"

PROBES = {  # exact-match accuracy at [clues_end], layers 1..8
    "cell":  ([0.52, 0.51, 0.64, 0.80, 0.81, 0.80, 0.79, 0.77], "coral", "cell state"),
    "cand":  ([0.07, 0.07, 0.35, 1.00, 1.00, 1.00, 0.98, 0.34], "gold", "candidates"),
    "sub":   ([0.35, 0.355, 0.74, 1.00, 1.00, 1.00, 1.00, 0.965], "teal", "substructures"),
}

PATCH = [14.0, 8.7, 15.0, 23.7, 24.8, 22.1, 21.8, 19.2]  # top-1 logit drop per patched layer
CLEAN = 16.8                                              # mean clean logit of the target

COSINE = [
    [-0.02, -0.02, -0.02, 0.31, 0.05, 0.04, -0.01, -0.01, -0.01],
    [-0.01, -0.01, -0.02, 0.33, 0.06, 0.06, -0.02, 0.00, 0.00],
    [-0.02, -0.03, -0.03, 0.33, 0.05, 0.04, -0.02, -0.02, -0.02],
    [-0.01, -0.01, -0.00, 0.33, 0.08, 0.07, -0.00, -0.01, -0.00],
    [-0.01, -0.02, -0.01, 0.34, 0.08, 0.07, -0.01, -0.01, -0.02],
    [-0.02, -0.01, -0.02, 0.33, 0.07, 0.06, -0.01, -0.02, -0.02],
    [0.32, 0.33, 0.34, 1.00, 0.64, 0.61, 0.33, 0.32, 0.33],
    [0.06, 0.06, 0.06, 0.67, 0.35, 0.30, 0.06, 0.06, 0.08],
    [0.07, 0.07, 0.07, 0.67, 0.34, 0.31, 0.07, 0.07, 0.07],
]

GOLD = "243,184,72"
TEAL = "79,209,197"
CORAL = "255,106,92"


def grid_lines(x0, y0, cs):
    out = []
    for k in range(10):
        cls = "thick" if k % 3 == 0 else "thin"
        out.append(f'<line class="{cls}" x1="{x0}" y1="{y0 + k*cs}" x2="{x0 + 9*cs}" y2="{y0 + k*cs}"/>')
        out.append(f'<line class="{cls}" x1="{x0 + k*cs}" y1="{y0}" x2="{x0 + k*cs}" y2="{y0 + 9*cs}"/>')
    return out


def rect(x, y, w, h, rgb, a, extra=""):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="rgba({rgb},{a})" {extra}/>'


def grid_task():
    cs, p = 34, 4
    n = 9 * cs + 2 * p
    out = [f'<svg class="sgrid" width="{n}" height="{n}" viewBox="0 0 {n} {n}">']
    for i, ch in enumerate(GRID):
        if ch != "0":
            r, c = divmod(i, 9)
            out.append(f'<text x="{p + c*cs + cs/2}" y="{p + r*cs + cs/2 + 7}">{ch}</text>')
    out += grid_lines(p, p, cs)
    out.append("</svg>")
    return "\n".join(out)


def hyp(kind):
    cs, p = 22, 3
    n = 9 * cs + 2 * p
    tr, tc = 4, 3  # R5C4, the cell of the decision slide
    out = [f'<svg class="sgrid" width="{n}" height="{n}" viewBox="0 0 {n} {n}">']
    if kind == "cell":
        out.append(rect(p + tc*cs, p + tr*cs, cs, cs, CORAL, 0.85))
    else:
        out.append(rect(p, p + tr*cs, 9*cs, cs, TEAL, 0.30))                  # row 5
        out.append(rect(p + tc*cs, p, cs, 9*cs, TEAL, 0.30))                  # column 4
        out.append(rect(p + 3*cs, p + 3*cs, 3*cs, 3*cs, TEAL, 0.22))          # box 5
    out += grid_lines(p, p, cs)
    if kind == "sub":
        out.append(f'<rect x="{p + tc*cs}" y="{p + tr*cs}" width="{cs}" height="{cs}" fill="none" '
                   f'stroke="rgb({GOLD})" stroke-width="2.5"/>')
    out.append("</svg>")
    return "\n".join(out)


def axes(W, H, L, R, T, B, ymax, yticks, ylabel, xlabel, fmt):
    pw, ph = W - L - R, H - T - B
    X = lambda i: L + pw * i / 7
    Y = lambda v: T + ph * (1 - v / ymax)
    out = [f'<svg class="chart" width="{W}" height="{H}" viewBox="0 0 {W} {H}">']
    for v in yticks:
        out.append(f'<line class="gridline" x1="{L}" y1="{Y(v):.1f}" x2="{L + pw}" y2="{Y(v):.1f}"/>')
        out.append(f'<text class="tick" x="{L - 10}" y="{Y(v) + 4:.1f}" text-anchor="end">{fmt(v)}</text>')
    for i in range(8):
        out.append(f'<text class="tick" x="{X(i):.1f}" y="{T + ph + 22}" text-anchor="middle">L{i+1}</text>')
    out.append(f'<line class="axis" x1="{L}" y1="{T + ph}" x2="{L + pw}" y2="{T + ph}"/>')
    out.append(f'<text class="axlabel" x="{L + pw/2}" y="{H - 4}" text-anchor="middle">{xlabel}</text>')
    out.append(f'<text class="axlabel" transform="translate(14,{T + ph/2}) rotate(-90)" text-anchor="middle">{ylabel}</text>')
    return out, X, Y


def polyline(vals, X, Y, var, label=None, dy=0):
    pts = " ".join(f"{X(i):.1f},{Y(v):.1f}" for i, v in enumerate(vals))
    out = [f'<polyline class="series" points="{pts}" style="stroke:var(--{var})"/>']
    out += [f'<circle cx="{X(i):.1f}" cy="{Y(v):.1f}" r="4.5" style="fill:var(--{var})"/>' for i, v in enumerate(vals)]
    if label:
        out.append(f'<text class="serieslabel" x="{X(7) + 12:.1f}" y="{Y(vals[-1]) + 5 + dy:.1f}" '
                   f'style="fill:var(--{var})">{label}</text>')
    return out


def probes():
    out, X, Y = axes(540, 340, 62, 116, 14, 52, 1.05, [0, 0.2, 0.4, 0.6, 0.8, 1.0],
                     "exact-match accuracy", "layer", lambda v: f"{v:.1f}")
    dys = {"cell": 0, "cand": 0, "sub": -6}
    for key in ("cell", "cand", "sub"):
        vals, var, label = PROBES[key]
        out += polyline(vals, X, Y, var, label, dys[key])
    out.append("</svg>")
    return "\n".join(out)


def patching():
    out, X, Y = axes(480, 330, 56, 24, 14, 52, 27, [0, 5, 10, 15, 20, 25],
                     "logit drop of the move", "patched layer", lambda v: f"{v:.0f}")
    out.append(f'<line class="clean" x1="{X(0):.1f}" y1="{Y(CLEAN):.1f}" x2="{X(7):.1f}" y2="{Y(CLEAN):.1f}"/>')
    out.append(f'<text class="cleanlabel" x="{X(7):.1f}" y="{Y(CLEAN) + 20:.1f}" text-anchor="end">clean logit of the move (mean)</text>')
    out += polyline(PATCH, X, Y, "teal")
    out.append("</svg>")
    return "\n".join(out)


def cosine():
    cs, p = 36, 4
    n = 9 * cs + 2 * p
    out = [f'<svg class="sgrid heat" width="{n}" height="{n}" viewBox="0 0 {n} {n}">']
    for r in range(9):
        for c in range(9):
            v = COSINE[r][c]
            a = max(v, 0) ** 0.8 * 0.92
            out.append(rect(p + c*cs, p + r*cs, cs, cs, GOLD, f"{a:.2f}"))
            cls = "hi" if v > 0.5 else ("mid" if v > 0.2 else "lo")
            txt = "1" if v >= 1 else f"{v:.2f}".replace("0.", ".").replace("-", "−")
            out.append(f'<text class="{cls}" x="{p + c*cs + cs/2}" y="{p + r*cs + cs/2 + 4}">{txt}</text>')
    out += grid_lines(p, p, cs)
    out.append(f'<rect x="{p + 3*cs}" y="{p + 6*cs}" width="{cs}" height="{cs}" fill="none" stroke="var(--text)" stroke-width="3"/>')
    out.append("</svg>")
    return "\n".join(out)


FIGURES = {
    "grid_task": grid_task,
    "hyp_cell": lambda: hyp("cell"),
    "hyp_sub": lambda: hyp("sub"),
    "probes": probes,
    "patching": patching,
    "cosine": cosine,
}


# ---------------------------------------------------------------------------
# Explainer diagrams for a general audience (slides "inside" and "look")
# ---------------------------------------------------------------------------

def strip(x, y, vals, cw=8, ch=12, extra=""):
    """A list of numbers drawn as a row of cells: gold for positive, teal for negative."""
    out = []
    for i, v in enumerate(vals):
        rgb = GOLD if v >= 0 else TEAL
        out.append(rect(x + i * cw, y, cw - 1, ch, rgb, f"{0.18 + 0.8 * min(abs(v), 1):.2f}"))
    if extra:
        out.append(f'<rect x="{x - 2}" y="{y - 2}" width="{len(vals) * cw + 3}" height="{ch + 4}" fill="none" {extra}/>')
    return out


def rand_vals(rng, n):
    return [rng.uniform(-1, 1) for _ in range(n)]


def inside():
    import random
    rng = random.Random(7)
    W, H = 470, 540
    cols = [55, 145, 235, 325]
    tokens = ["The", "cat", "sat", "on"]
    bands = [400, 280, 160]           # centres of the three layer bands
    levels = [458, 338, 218, 98]      # where the activations are drawn
    out = [f'<svg class="diagram" width="{W}" height="{H}" viewBox="0 0 {W} {H}">']
    # layer bands
    for k, yc in enumerate(bands):
        out.append(f'<rect class="band" x="8" y="{yc - 34}" width="366" height="68" rx="10"/>')
        name = ["layer 1", "layer 2", "layer 32"][k]
        out.append(f'<text class="bandlabel" x="16" y="{yc - 20}">{name}</text>')
        # attention: information flows from earlier tokens to later ones
        for i, j in [(0, 3), (1, 3), (2, 3), (0, 1), (1, 2), (0, 2)]:
            x0, x1 = cols[i], cols[j]
            h = 10 + 5 * (j - i)
            out.append(f'<path class="attn" d="M{x0},{yc + 14} Q{(x0 + x1) / 2},{yc + 14 - h * 2} {x1},{yc + 14}"/>')
    out.append(f'<text class="bandlabel dots" x="191" y="{(bands[1] + bands[2]) / 2 + 6}">⋮</text>')
    # the streams, the tokens, the activations
    for c, tok in zip(cols, tokens):
        out.append(f'<line class="stream" x1="{c}" y1="476" x2="{c}" y2="{levels[-1] + 6}"/>')
        out.append(f'<rect class="tok" x="{c - 32}" y="488" width="64" height="34" rx="8"/>')
        out.append(f'<text class="toktext" x="{c}" y="511">{tok}</text>')
        for y in levels:
            out += strip(c - 28, y - 6, rand_vals(rng, 7))
    # label one list of numbers
    out.append(f'<text class="actlabel" x="{cols[-1] + 38}" y="{levels[1] + 4}">← activations</text>')
    # output scores above the last token
    out.append(f'<line class="stream" x1="{cols[-1]}" y1="{levels[-1] - 8}" x2="{cols[-1]}" y2="62"/>')
    out.append(f'<text class="bandlabel" x="{cols[-1] + 14}" y="16">next token?</text>')
    for k, (word, pr) in enumerate([("the", 0.62), ("a", 0.21), ("my", 0.08)]):
        y = 26 + k * 17
        out.append(f'<text class="outword" x="{cols[-1] + 48}" y="{y + 11}" text-anchor="end">{word}</text>')
        out.append(rect(cols[-1] + 54, y + 1, int(110 * pr), 12, GOLD, 0.85))
    out.append("</svg>")
    return "\n".join(out)


def icon_record():
    import random
    rng = random.Random(3)
    out = ['<svg class="diagram icon" width="230" height="120" viewBox="0 0 230 120">']
    for k, label in enumerate(["input 1", "input 2", "input 3", "input 4", "…"]):
        y = 8 + k * 22
        out.append(f'<text class="bandlabel" x="4" y="{y + 11}">{label}</text>')
        if label != "…":
            out += strip(62, y, rand_vals(rng, 16), cw=10, ch=14)
    out.append("</svg>")
    return "\n".join(out)


def icon_read():
    import random
    rng = random.Random(5)
    out = ['<svg class="diagram icon" width="230" height="120" viewBox="0 0 230 120">']
    for _ in range(26):
        x, y = rng.gauss(70, 18), rng.gauss(40, 14)
        out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4" style="fill:var(--gold)"/>')
        x, y = rng.gauss(160, 18), rng.gauss(82, 14)
        out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4" style="fill:var(--teal)"/>')
    out.append('<line class="sep" x1="60" y1="116" x2="175" y2="4"/>')
    out.append('<text class="bandlabel" x="12" y="114">false</text><text class="bandlabel" x="196" y="16">true</text>')
    out.append("</svg>")
    return "\n".join(out)


def icon_edit():
    import random
    rng = random.Random(11)
    vals = rand_vals(rng, 12)
    out = ['<svg class="diagram icon" width="230" height="120" viewBox="0 0 230 120">']
    out.append('<text class="bandlabel" x="4" y="14">The Eiffel Tower is in</text>')
    out += strip(4, 26, vals, cw=10, ch=14)
    out.append('<text class="outword" x="136" y="38">→ Paris</text>')
    edited = list(vals)
    out += strip(4, 76, edited, cw=10, ch=14)
    out.append(f'<rect x="54" y="74" width="11" height="18" fill="var(--coral)" stroke="var(--text)" stroke-width="1.2"/>')
    out.append('<path class="edit" d="M59,48 L59,68"/><path class="edit" d="M54,62 L59,69 L64,62"/>')
    out.append('<text class="outword coral" x="136" y="88">→ Rome</text>')
    out.append("</svg>")
    return "\n".join(out)


FIGURES.update({
    "inside": inside,
    "icon_record": icon_record,
    "icon_read": icon_read,
    "icon_edit": icon_edit,
})


def main():
    html = HTML.read_text()
    for name, make in FIGURES.items():
        pat = re.compile(rf"(<!--svg:{name}-->).*?(<!--/svg:{name}-->)", re.S)
        if not pat.search(html):
            raise SystemExit(f"marker svg:{name} not found in index.html")
        svg = make()
        html = pat.sub(lambda m: m.group(1) + "\n" + svg + "\n" + m.group(2), html)
    HTML.write_text(html)
    print("wrote", ", ".join(FIGURES))


if __name__ == "__main__":
    main()
