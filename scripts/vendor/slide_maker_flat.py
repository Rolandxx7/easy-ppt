# Extracted unmodified from addsumtech/slides_maker, MIT.
# Copyright (c) 2026 Leo-Lyu. See LICENSE-slide-maker.txt and provenance.json.
from pptx.oxml.ns import qn

def _flat(shape):
    """Remove the inherited theme <p:style> from a generated shape.

    python-pptx stamps every autoshape / connector / freeform with
    `<p:style><a:effectRef idx="2">`, which resolves to the theme's soft drop shadow. Setting
    `shadow.inherit = False` writes an empty `<a:effectLst/>` into spPr — PowerPoint honours that,
    **LibreOffice does not**, and LibreOffice is what the render loop and the visual critic look at.
    Measured under a plain box: a ~10px grey gradient (185,185,185) -> white below every edge.

    The result was a soft shadow under every card, chip, callout, tile, node and island in every
    deck this skill has produced — the single artifact that most separates "2010 SmartArt" from
    "flat editorial". Shadows are still available, but only when a caller ASKS: `offset_shadow()`
    draws a deliberate hard shadow, and `elevation=` writes a real `<a:outerShdw>`.
    """
    try:
        el = shape._element.find(qn("p:style"))
        if el is not None:
            el.getparent().remove(el)
    except Exception:
        pass
    return shape
