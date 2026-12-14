#!/usr/bin/env python3
"""Render complete PPTX variants together; expose evidence without aesthetic scores.

Example: python scripts/compare_decks.py --deck Old=old.pptx
         --deck New=new.pptx --output-dir comparison
Images are actual PPTX renders. Labels and source order are caller-controlled,
so a separate reviewer may receive anonymous images without the source manifest.
"""
import argparse
import hashlib
import html
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from easy_ppt.process import run_tool
from render_pptx_preview import render_environment, libreoffice_environment


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def deck_inventory(path):
    from pptx import Presentation
    prs = Presentation(str(path))
    pages = []
    for slide in prs.slides:
        texts, fonts, types = [], set(), {}
        for shape in slide.shapes:
            kind = str(shape.shape_type)
            types[kind] = types.get(kind, 0) + 1
            if shape.has_text_frame:
                texts.append(shape.text)
                for paragraph in shape.text_frame.paragraphs:
                    fonts.update(run.font.name for run in paragraph.runs if run.font.name)
            if shape.has_table:
                texts.extend(cell.text for row in shape.table.rows for cell in row.cells)
        pages.append({'text': texts, 'requested_fonts': sorted(fonts), 'native_shape_types': types})
    return {'size_emu': [prs.slide_width, prs.slide_height], 'pages': pages}


def pdf_audit(pptx, output):
    """Keep a PDF for independently checking actual fonts/text, using preview's env."""
    env = render_environment(output)
    office = shutil.which('soffice') or shutil.which('libreoffice')
    if not office:
        raise ValueError('Comparison PDF/font audit requires local LibreOffice/soffice')
    with tempfile.TemporaryDirectory(prefix='easy-ppt-compare-') as tmp:
        profile = (Path(tmp)/'profile').as_uri()
        result = run_tool([office, '--headless', '-env:UserInstallation='+profile,
                           '--convert-to', 'pdf', '--outdir', str(output), str(pptx)],
                          text=True, timeout=180, env=libreoffice_environment(env))
        if result.returncode or not (output/(pptx.stem+'.pdf')).exists():
            raise ValueError('PDF audit failed: '+result.stdout+' '+result.stderr)
    pdf = output/(pptx.stem+'.pdf')
    from pypdf import PdfReader
    from pypdf.generic import ContentStream
    reader = PdfReader(str(pdf))
    pages = []
    def collect_fonts(stream, resources, seen):
        result = set()
        resources = resources.get_object()
        for operands, operation in ContentStream(stream, reader).operations:
            if operation == b'Tf':
                font = resources['/Font'][operands[0]].get_object()
                result.add(str(font.get('/BaseFont', 'unknown')))
            elif operation == b'Do':
                ref = resources['/XObject'].raw_get(operands[0])
                key = (getattr(ref, 'idnum', id(ref)), getattr(ref, 'generation', None))
                if key in seen: continue
                seen.add(key)
                item = ref.get_object()
                if item.get('/Subtype') == '/Form':
                    result.update(collect_fonts(item, item.get('/Resources', resources), seen))
        return result
    for i, page in enumerate(reader.pages, 1):
        pages.append({'page': i, 'used_base_fonts': sorted(collect_fonts(page.get_contents(), page['/Resources'], set()))})
    (output/'actual-fonts.json').write_text(json.dumps(pages, indent=2)+'\n', encoding='utf-8')
    (output/'actual-text.txt').write_text('\n\f\n'.join(page.extract_text() or '' for page in reader.pages), encoding='utf-8')
    return {'pdf_sha256': sha(pdf), 'font_reader': 'pypdf Tf operators including referenced Form XObjects', 'fonts_by_page': pages}


def compose_images(folders, labels, pages, output):
    from PIL import Image, ImageDraw
    cell_w, header = 1000, 42
    for page in range(1, pages+1):
        originals = [Image.open(folder/('page-%d.png'%page)).convert('RGB') for folder in folders]
        height = max(round(im.height*cell_w/im.width) for im in originals)
        sheet = Image.new('RGB', (cell_w*len(labels), height+header), '#e7e9ed')
        draw = ImageDraw.Draw(sheet)
        for i, (label, original) in enumerate(zip(labels, originals)):
            caption = label if label.isascii() else 'Variant %d'%(i+1)
            draw.text((i*cell_w+14, 14), '%s / Page %d'%(caption, page), fill='#202020')
            im = original.copy(); im.thumbnail((cell_w, height))
            sheet.paste(im, (i*cell_w+(cell_w-im.width)//2, header+(height-im.height)//2))
        sheet.save(output/('page-%d.png'%page))
    rows = []
    for page in range(1, pages+1):
        cells = ''.join('<td><a href="variant-%d/page-%d.png"><img loading="lazy" src="variant-%d/page-%d.png" alt="%s page %d"></a></td>'%(i, page, i, page, html.escape(label, quote=True), page) for i, label in enumerate(labels, 1))
        rows.append('<tr><th>%d</th>%s</tr>'%(page, cells))
    headers = ''.join('<th>%s</th>'%html.escape(label) for label in labels)
    document = '''<!doctype html><html lang="zh"><meta charset="utf-8"><title>Actual PPTX comparison</title>
<style>body{font:16px system-ui;background:#e7e9ed;color:#202020;margin:24px}table{width:100%;table-layout:fixed;border-spacing:10px}th{padding:8px}th:first-child{width:24px}td{vertical-align:top}img{width:100%;display:block;box-shadow:0 1px 5px #888}a:focus{outline:3px solid #2864bc}p{max-width:80ch}</style>
<h1>Actual PPTX comparison</h1><p>Each image is rendered from its complete PPTX in the same environment. Click a page to inspect the full image. These images do not imply a quality ranking; compare against the source facts and the declared evaluation criteria.</p>
<table><thead><tr><th>#</th>'''+headers+'</tr></thead><tbody>'+''.join(rows)+'</tbody></table></html>'
    (output/'index.html').write_text(document, encoding='utf-8')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--deck', action='append', required=True, metavar='LABEL=PATH')
    parser.add_argument('--output-dir', required=True, type=Path)
    parser.add_argument('--materials', type=Path, help='Optional source material retained with its SHA256')
    args = parser.parse_args()
    try:
        if len(args.deck)<2:
            raise ValueError('Provide at least two --deck LABEL=PATH arguments')
        entries = []
        for value in args.deck:
            label, sep, filename = value.partition('=')
            if not sep or not label or not Path(filename).is_file():
                raise ValueError('Each deck must be LABEL=an-existing-PPTX')
            entries.append((label, Path(filename).resolve()))
        if len(set(label for label, _ in entries))!=len(entries):
            raise ValueError('Labels must be unique')
        output = args.output_dir.resolve(); output.mkdir(parents=True, exist_ok=True)
        records, folders, contexts = [], [], []
        for i, (label, path) in enumerate(entries, 1):
            original_sha = sha(path)
            folder = output/('variant-%d'%i); folder.mkdir(exist_ok=True)
            command = [sys.executable, str(Path(__file__).with_name('render_pptx_preview.py')), str(path), '--output-dir', str(folder), '--contact-sheet']
            result = run_tool(command, text=True, timeout=300)
            (folder/'render.log').write_text(result.stdout+result.stderr, encoding='utf-8')
            if result.returncode:
                raise ValueError(label+': actual rendering failed; see '+str(folder/'render.log'))
            inventory = deck_inventory(path)
            (folder/'native-inventory.json').write_text(json.dumps(inventory, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
            audit = pdf_audit(path, folder)
            if sha(path) != original_sha:
                raise ValueError(label+': source changed during rendering; finish production before comparison')
            context = json.loads((folder/'render-context.json').read_text(encoding='utf-8'))['renderer']
            contexts.append(context); folders.append(folder)
            records.append({'label': label, 'source': str(path), 'sha256': original_sha, 'pages': len(inventory['pages']), 'renderer': context, 'font_audit': audit, 'page_png_sha256': [sha(folder/('page-%d.png'%p)) for p in range(1, len(inventory['pages'])+1)]})
            print('Rendered and audited '+label, flush=True)
        if any(c!=contexts[0] for c in contexts):
            raise ValueError('Rendering environments differ; comparison is not matched')
        if len({r['pages'] for r in records})!=1:
            raise ValueError('Page counts differ; explicitly align topics before comparison')
        count = records[0]['pages']
        compose_images(folders, [label for label, _ in entries], count, output)
        manifest = {'variants': records, 'page_count': count, 'quality_ranking': None}
        if args.materials:
            manifest['materials_sha256'] = sha(args.materials)
            if args.materials.resolve() != output/'materials.md':
                shutil.copyfile(args.materials, output/'materials.md')
        (output/'comparison-manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
        print('Comparison: '+str(output/'index.html'))
        return 0
    except (OSError, ValueError, ImportError, subprocess.SubprocessError) as exc:
        print('ERROR: '+str(exc), file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())
