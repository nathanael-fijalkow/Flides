"""
Turn the paper's white-background figures (img/fig/*.png) into dark-theme
versions with a transparent background (img/fig/dark/*.png):
lightness is inverted with hue and saturation kept, then black is unblended
into transparency, so the figure sits on the canvas without a frame.

    uv run --with pillow --with numpy art/darken.py
"""
from pathlib import Path
import numpy as np
from PIL import Image

SRC = Path(__file__).resolve().parent.parent / "img" / "fig"
DST = SRC / "dark"
DST.mkdir(exist_ok=True)

TEXT = np.array([0xee, 0xe7, 0xd8]) / 255  # deck text colour for greys


def darken(rgb):
    mx, mn = rgb.max(-1), rgb.min(-1)
    l = (mx + mn) / 2
    # invert lightness, keep hue and chroma: shift every channel by the same amount
    shift = (1 - l) - l
    out = np.clip(rgb + shift[..., None], 0, 1)
    # greys become the warm text colour instead of pure white
    grey = (mx - mn) < 0.06
    out[grey] = (out[grey].mean(-1, keepdims=True) * TEXT)
    a = out.max(-1)
    col = np.where(a[..., None] > 1e-3, out / np.maximum(a[..., None], 1e-3), 0)
    return np.dstack([col, np.clip(a * 1.08, 0, 1)])


for f in sorted(SRC.glob("*.png")):
    rgb = np.asarray(Image.open(f).convert("RGB")).astype(float) / 255
    Image.fromarray((darken(rgb) * 255).astype(np.uint8), "RGBA").save(DST / f.name, optimize=True)
    print("dark/" + f.name)
