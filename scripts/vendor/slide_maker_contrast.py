# Extracted from slide-maker, MIT. Copyright (c) 2026 Leo-Lyu.
# See LICENSE-slide-maker.txt and assets/design-library/slide-maker/provenance.json.

def _hex(c):
    return c.lstrip("#").upper()

def _lum(c):
    c = _hex(c)
    v = [int(c[i:i + 2], 16) / 255.0 for i in (0, 2, 4)]
    v = [x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4 for x in v]
    return 0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2]

def _contrast(a, b):
    la, lb = sorted((_lum(a), _lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)
