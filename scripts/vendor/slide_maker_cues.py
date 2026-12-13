# Copyright (c) 2026 Leo-Lyu. MIT License; see LICENSE-slide-maker.txt.
# Unmodified _load/cues from slide-maker c26796053af2d74e9eb8ef1f9ba5d8aefa27a3d6.
SIDE = 480

def _load(png):
    from PIL import Image
    im = Image.open(png).convert("RGB")
    im.thumbnail((SIDE, SIDE))
    return im


def cues(png):
    """The seven cues for one rendered page, each roughly 0..1 (higher = more of that thing)."""
    import numpy as np
    im = _load(png)
    a = np.asarray(im, dtype=np.float64)
    h, w, _ = a.shape
    r, g, b = a[:, :, 0], a[:, :, 1], a[:, :, 2]
    lum = 0.2126 * r + 0.7152 * g + 0.0722 * b

    # WHITESPACE — share of the page within a whisker of the modal (ground) tone. Not "how white":
    # a dark register's ground is its whitespace, and calling a dark deck 0% empty would be wrong.
    hist = np.bincount((lum / 4).astype(np.int64).ravel(), minlength=64)
    ground = float(hist.argmax() * 4)
    whitespace = float((np.abs(lum - ground) < 10).mean())

    # COLORFULNESS — Hasler & Süsstrunk's opponent-axis measure, the standard one, normalised so a
    # vivid page lands near 1.
    rg, yb = r - g, 0.5 * (r + g) - b
    colorfulness = min(1.0, float((rg.std() ** 2 + yb.std() ** 2) ** 0.5
                                  + 0.3 * (rg.mean() ** 2 + yb.mean() ** 2) ** 0.5) / 110.0)

    # EDGE DENSITY — share of pixels on a luminance edge. This is the cue that separates a composed
    # page from an empty one and from a cluttered one, and nothing here measured it.
    gx = np.abs(np.diff(lum, axis=1))[:-1, :]
    gy = np.abs(np.diff(lum, axis=0))[:, :-1]
    edge_density = float(((gx + gy) > 24).mean())

    # BRIGHTNESS CONTRAST — spread of tone, p95 to p5, over the full range.
    brightness_contrast = float((np.percentile(lum, 95) - np.percentile(lum, 5)) / 255.0)

    # TEXT DENSITY — small connected ink, approximated by edge pixels in the mid-frequency band:
    # type edges cluster tightly, a photograph's do not.
    fine = (gx + gy) > 40
    text_density = float(fine.mean())

    # COLOUR HARMONY — how few hues carry the page. A register is a small set of hues used well;
    # this reads high when the page's chroma sits in one or two families.
    mx, mn = a.max(axis=2), a.min(axis=2)
    chroma = mx - mn
    mask = chroma > 28
    if mask.sum() < 40:
        harmony = 1.0                       # a near-neutral page is trivially harmonious
    else:
        hue = np.zeros_like(lum)
        with np.errstate(invalid="ignore", divide="ignore"):
            d = np.where(chroma == 0, 1, chroma)
            hr = ((g - b) / d) % 6
            hg = ((b - r) / d) + 2
            hb = ((r - g) / d) + 4
            hue = np.where(mx == r, hr, np.where(mx == g, hg, hb)) * 60.0
        hh = np.bincount((hue[mask] / 15).astype(np.int64) % 24, minlength=24).astype(float)
        hh /= hh.sum()
        harmony = float(np.sort(hh)[-3:].sum())   # share held by the top three hue families

    # LAYOUT BALANCE — how evenly ink sits about the vertical and horizontal axes. 1 is balanced;
    # a deliberately asymmetric page reads lower, which is information, not a fault.
    ink = 255.0 - lum if ground > 127 else lum
    ink = np.clip(ink - np.percentile(ink, 20), 0, None)
    tot = ink.sum() or 1.0
    cx = float((ink.sum(axis=0) * np.arange(w)).sum() / tot) / w
    cy = float((ink.sum(axis=1) * np.arange(h)).sum() / tot) / h
    balance = float(1.0 - min(1.0, 2.0 * ((cx - 0.5) ** 2 + (cy - 0.5) ** 2) ** 0.5))

    return {"whitespace": whitespace, "colorfulness": colorfulness,
            "edge_density": edge_density, "brightness_contrast": brightness_contrast,
            "text_density": text_density, "colour_harmony": harmony,
            "layout_balance": balance}
