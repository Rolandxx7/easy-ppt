#!/usr/bin/env python3
"""Maintainer-only: normalize pinned local SVGs to native path commands.

Requires fontTools only for this import step, not for slide generation.
No network or code execution from SVG inputs.
"""
from pathlib import Path
import json
from fontTools.svgLib.path import SVGPath
from fontTools.pens.recordingPen import RecordingPen
from fontTools.pens.qu2cuPen import Qu2CuPen

root=Path(__file__).resolve().parents[1]/'assets/icons/lucide'
result={}
for path in sorted(root.glob('*.svg')):
    pen=RecordingPen()
    SVGPath(str(path)).draw(Qu2CuPen(pen,.01,all_cubic=True))
    ops=[]
    for op,pts in pen.value:
        if op=='endPath': continue
        code={'moveTo':'M','lineTo':'L','curveTo':'C','closePath':'Z'}[op]
        ops.append([code]+[round(float(n),6) for xy in pts for n in xy])
    result[path.stem]=ops
(root/'native-paths.json').write_text(json.dumps(result,separators=(',',':'))+'\n')
print('Normalized',len(result),'icons')
