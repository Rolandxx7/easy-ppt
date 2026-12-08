#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""extract_materials - extract text from user-provided source files.

Supports: .docx, .pptx (incl. speaker notes), .pdf, .txt, .md, .html.
Output: clean plain text to stdout, or to a file with -o.

Usage:
    python extract_materials.py <file1> [file2 ...] [-o materials.md]
"""

import argparse
import os
import sys

if sys.stdout.encoding and sys.stdout.encoding.lower().replace("-", "") != "utf8":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass


def extract_txt(path):
    with open(path, encoding="utf-8", errors="replace") as f:
        return f.read()


def extract_docx(path):
    from docx import Document
    doc = Document(path)
    parts = []
    for para in doc.paragraphs:
        text = para.text.strip()
        if not text:
            continue
        style = (para.style.name or "").lower()
        if "heading 1" in style:
            parts.append(f"# {text}")
        elif "heading 2" in style:
            parts.append(f"## {text}")
        elif "heading" in style:
            parts.append(f"### {text}")
        else:
            parts.append(text)
    for i, table in enumerate(doc.tables, 1):
        parts.append(f"\n[表格 {i}]")
        for row in table.rows:
            cells = [c.text.strip().replace("\n", " ") for c in row.cells]
            parts.append("| " + " | ".join(cells) + " |")
    return "\n\n".join(parts)


def extract_pptx(path):
    from pptx import Presentation
    prs = Presentation(path)
    parts = []
    for i, slide in enumerate(prs.slides, 1):
        parts.append(f"\n## 原 PPT 第 {i} 页")
        texts = []
        for shape in slide.shapes:
            if shape.has_text_frame:
                t = shape.text_frame.text.strip()
                if t:
                    texts.append(t)
            if shape.has_table:
                for row in shape.table.rows:
                    texts.append("| " + " | ".join(
                        c.text.strip() for c in row.cells) + " |")
        parts.extend(texts)
        if slide.has_notes_slide:
            notes = slide.notes_slide.notes_text_frame.text.strip()
            if notes:
                parts.append(f"[备注] {notes}")
    return "\n".join(parts)


def extract_pdf(path):
    try:
        from pypdf import PdfReader
    except ImportError:
        try:
            from PyPDF2 import PdfReader  # fallback for older environments
        except ImportError:
            sys.stderr.write(
                "PDF extraction needs pypdf: pip install pypdf\n")
            return None
    reader = PdfReader(path)
    parts = []
    for i, page in enumerate(reader.pages, 1):
        text = (page.extract_text() or "").strip()
        if text:
            parts.append(f"\n## PDF 第 {i} 页\n{text}")
    if not parts:
        sys.stderr.write(
            f"WARNING: no text extracted from {path} (likely a scanned/image PDF; "
            "OCR is not supported here)\n")
    return "\n".join(parts)


def extract_html(path):
    from bs4 import BeautifulSoup
    with open(path, encoding="utf-8", errors="replace") as f:
        soup = BeautifulSoup(f.read(), "html.parser")
    for tag in soup(["script", "style"]):
        tag.decompose()
    return soup.get_text("\n", strip=True)


EXTRACTORS = {
    ".docx": extract_docx,
    ".pptx": extract_pptx,
    ".pdf": extract_pdf,
    ".txt": extract_txt,
    ".md": extract_txt,
    ".markdown": extract_txt,
    ".html": extract_html,
    ".htm": extract_html,
}


def main():
    ap = argparse.ArgumentParser(description="Extract text from source documents")
    ap.add_argument("files", nargs="+", help="source files (.docx/.pptx/.pdf/.txt/.md/.html)")
    ap.add_argument("-o", "--output", help="write combined output to this file")
    args = ap.parse_args()

    outputs = []
    for path in args.files:
        if not os.path.exists(path):
            sys.stderr.write(f"ERROR: file not found: {path}\n")
            return 1
        ext = os.path.splitext(path)[1].lower()
        fn = EXTRACTORS.get(ext)
        if fn is None:
            sys.stderr.write(
                f"ERROR: unsupported file type '{ext}' for {path} "
                f"(supported: {', '.join(sorted(EXTRACTORS))})\n")
            return 1
        text = fn(path)
        if text is None:
            return 1
        header = f"\n\n===== 来源文件: {os.path.basename(path)} =====\n"
        outputs.append(header + (text or "(no extractable text)"))

    combined = "\n".join(outputs).strip() + "\n"
    if args.output:
        with open(args.output, "w", encoding="utf-8") as f:
            f.write(combined)
        print(f"OK: extracted {len(args.files)} file(s) -> {args.output}")
    else:
        print(combined)
    return 0


if __name__ == "__main__":
    sys.exit(main())
