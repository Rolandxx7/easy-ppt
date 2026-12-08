#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Render the actual PPTX to PNG pages using LibreOffice and Poppler.

Usage:
    python scripts/render_pptx_preview.py topic/deck.pptx
    python scripts/render_pptx_preview.py topic/deck.pptx --output-dir topic/pptx-preview

Requires `soffice` (LibreOffice) and `pdftoppm` (Poppler). This preview is rendered
from the final PPTX, unlike validate_deck.py's HTML layout sketch.
"""

import argparse
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pptx", help="final PowerPoint file")
    parser.add_argument("--output-dir", help="directory for rendered PNG pages")
    args = parser.parse_args()

    pptx = Path(args.pptx).resolve()
    if not pptx.is_file():
        print("ERROR: PPTX not found: {}".format(pptx), file=sys.stderr)
        return 2
    soffice = shutil.which("soffice") or shutil.which("libreoffice")
    pdftoppm = shutil.which("pdftoppm")
    if not soffice or not pdftoppm:
        missing = [name for name, path in (("LibreOffice/soffice", soffice),
                                           ("Poppler/pdftoppm", pdftoppm)) if not path]
        print("ERROR: missing preview dependency: {}".format(", ".join(missing)), file=sys.stderr)
        return 2

    output = Path(args.output_dir).resolve() if args.output_dir else pptx.parent / "pptx-preview"
    output.mkdir(parents=True, exist_ok=True)
    for previous in output.glob("page-*.png"):
        previous.unlink()
    with tempfile.TemporaryDirectory(prefix="pptx-preview-") as temp_dir:
        temp = Path(temp_dir)
        profile = (temp / "lo-profile").as_uri()
        try:
            subprocess.run(
                [soffice, "--headless", "-env:UserInstallation=" + profile,
                 "--convert-to", "pdf", "--outdir", str(temp), str(pptx)],
                check=True, capture_output=True, text=True, timeout=180,
            )
            pdf = temp / (pptx.stem + ".pdf")
            if not pdf.is_file():
                raise RuntimeError("LibreOffice did not create the expected PDF")
            prefix = output / "page"
            subprocess.run(
                [pdftoppm, "-png", "-r", "144", str(pdf), str(prefix)],
                check=True, capture_output=True, text=True, timeout=180,
            )
        except (subprocess.SubprocessError, OSError, RuntimeError) as exc:
            print("ERROR: cannot render PPTX preview: {}".format(exc), file=sys.stderr)
            return 2

    images = sorted(output.glob("page-*.png"),
                    key=lambda p: int(p.stem.rsplit("-", 1)[-1]))
    if not images:
        print("ERROR: no preview pages were rendered", file=sys.stderr)
        return 2
    print("Rendered {} PPTX page(s) to {}".format(len(images), output))
    return 0


if __name__ == "__main__":
    sys.exit(main())
