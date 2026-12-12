#!/usr/bin/env python3
"""Render actual PPTX with a host tool or LibreOffice + Poppler, caching the results.

A changed deck still requires one full PDF conversion; only changed/selected PNGs
are rasterized. Shared resources conservatively invalidate all page caches.
"""
import argparse
from io import BytesIO
import hashlib
import json
import os
import platform
import shutil
import subprocess
import sys
import tempfile
import zipfile
from xml.sax.saxutils import escape
from pathlib import Path
from easy_ppt.process import run_tool
from easy_ppt.contract import digest, read_json, write_json


def sha(data): return hashlib.sha256(data).hexdigest()


def render_environment(output):
    env=os.environ.copy()
    # macOS command-line LibreOffice/fontconfig can omit Apple's CJK font directories.
    # Keep this local to the preview subprocesses; never alter the user's font setup.
    if sys.platform=='darwin' and not env.get('FONTCONFIG_FILE'):
        config=output/'fonts.conf'
        paths=[Path('/System/Library/Fonts'),Path('/Library/Fonts'),Path.home()/'Library/Fonts']
        text='<?xml version="1.0"?><!DOCTYPE fontconfig SYSTEM "fonts.dtd"><fontconfig>'
        text+='<include ignore_missing="yes">/etc/fonts/fonts.conf</include>'
        text+=''.join('<dir>'+escape(str(p))+'</dir>' for p in paths if p.is_dir())
        text+='<cachedir>'+escape(str(output/'font-cache'))+'</cachedir></fontconfig>'
        config.write_text(text,encoding='utf-8');env['FONTCONFIG_FILE']=str(config)
    return env


def libreoffice_environment(env):
    office_env = env.copy()
    if sys.platform == 'win32':
        office_env.update(SAL_DISABLE_PRINTERLIST='1', SAL_DISABLE_DEFAULTPRINTER='1')
    return office_env


def rendered_part_hash(name,data):
    # Embedded Excel packages contain ZIP timestamps and document properties that
    # change on every native chart rebuild without changing chart values/styles.
    if name.startswith('ppt/embeddings/') and name.endswith('.xlsx'):
        try:
            with zipfile.ZipFile(BytesIO(data)) as book:
                content={n:sha(book.read(n)) for n in book.namelist() if not n.startswith('docProps/')}
            return sha(json.dumps(content,sort_keys=True).encode())
        except zipfile.BadZipFile:
            pass
    return sha(data)


def page_keys(pptx, renderer=''):
    with zipfile.ZipFile(pptx) as z:
        names=z.namelist()
        shared={n:rendered_part_hash(n,z.read(n)) for n in names if not n.startswith('ppt/slides/') and not n.startswith('docProps/')}
        context=json.dumps(shared,sort_keys=True)+renderer
        pages=sorted([n for n in names if n.startswith('ppt/slides/slide') and n.endswith('.xml')],key=lambda n:int(Path(n).stem[5:]))
        result={}
        for i,n in enumerate(pages,1):
            rel='ppt/slides/_rels/'+Path(n).name+'.rels'
            result[i]=sha(context.encode()+z.read(n)+(z.read(rel) if rel in names else b''))
        return result


def contact_sheet(paths, output):
    from PIL import Image, ImageDraw
    cols=min(3,len(paths)); cell_w,cell_h=480,302
    sheet=Image.new('RGB',(cols*cell_w,((len(paths)+cols-1)//cols)*cell_h),'#e7e9ed')
    draw=ImageDraw.Draw(sheet)
    for i,path in enumerate(paths):
        image=Image.open(path).convert('RGB'); image.thumbnail((464,264))
        x=(i%cols)*cell_w+(cell_w-image.width)//2; y=(i//cols)*cell_h+10
        sheet.paste(image,(x,y)); draw.text(((i%cols)*cell_w+10,(i//cols)*cell_h+280),path.stem,fill='#202020')
    Path(output).parent.mkdir(parents=True,exist_ok=True); sheet.save(output)


def selected_pages(value, keys):
    chosen = sorted({int(s.strip()) for s in value.split(',')}) if value else sorted(keys)
    if not chosen or not set(chosen) <= set(keys):
        raise ValueError('invalid --pages')
    return chosen


def host_preview(pptx, output, renderer, args, approved_page=None):
    """Exchange files with a tool-only host. Never start a local rendering process."""
    from PIL import Image
    from xml.etree import ElementTree as ET
    pages = selected_pages(args.pages, page_keys(pptx))
    content_hash = sha(pptx.read_bytes())
    request = {'pptx': str(pptx), 'pptx_sha256': content_hash, 'renderer': renderer, 'pages': pages}
    inbox = output / 'host-jobs' / digest(request)
    inbox.mkdir(parents=True, exist_ok=True)
    write_json(inbox/'request.json', request)
    with zipfile.ZipFile(pptx) as deck:
        size = ET.fromstring(deck.read('ppt/presentation.xml')).find('{*}sldSz')
        ratio = int(size.attrib['cx']) / int(size.attrib['cy']) if size is not None else None
    sources = [inbox/f'page-{i}.png' for i in pages]
    if not all(path.is_file() for path in sources):
        print(f'等待宿主渲染实际 PPTX，任务文件：{inbox/"request.json"}')
        return 3
    pixel_hashes = {}
    for number, path in zip(pages, sources):
        with Image.open(path) as img:
            if img.format != 'PNG' or (ratio and abs(img.width - img.height * ratio) > max(2, img.width*.005)):
                raise ValueError('宿主页图格式或画幅与实际 PPTX 不符：'+str(path))
            rgb = img.convert('RGB')
            pixel_hashes[str(number)] = digest([rgb.size, sha(rgb.tobytes())])
    if approved_page and str(approved_page['number']) in pixel_hashes:
        if pixel_hashes[str(approved_page['number'])] != approved_page['pixels']:
            raise ValueError('成品代表页与选定的宿主页图不一致，请核对字体、分辨率、导出环境及内容')
    for path in sources:
        shutil.copyfile(path, output/path.name)
    if args.contact_sheet:
        contact_sheet(sources, output/args.contact_sheet)
    write_json(output/'render-context.json', {'pptx':str(pptx), 'pptx_sha256': content_hash, 'renderer': renderer, 'pages': pages, 'pixels': pixel_hashes})
    print(f'已接收宿主 {renderer["environment"]} 的实际页图：{pages}')
    return 0


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('pptx'); p.add_argument('--output-dir'); p.add_argument('--pages',help='1,4,6; original PPTX page numbers')
    p.add_argument('--contact-sheet',nargs='?',const='contact-sheet.png'); p.add_argument('--force',action='store_true')
    args=p.parse_args(argv)
    try:
        pptx=Path(args.pptx).resolve()
        if not pptx.is_file(): raise ValueError('PPTX not found: '+str(pptx))
        output=Path(args.output_dir).resolve() if args.output_dir else pptx.parent/'pptx-preview'
        output.mkdir(parents=True,exist_ok=True)
        contract = pptx.with_suffix('.contract.json')
        choice = (read_json(contract).get('style_selection') or {}) if contract.exists() else {}
        expected = choice.get('preview_renderer')
        host = os.environ.get('EASY_PPT_HOST_RENDERER', '').strip()
        if expected and expected['backend'] == 'host' and not host:
            host = expected['environment']
        if host:
            renderer = {'backend': 'host', 'environment': host}
            if expected and renderer != expected:
                raise ValueError('宿主渲染环境与已确认样板不一致')
            if args.force:
                raise ValueError('宿主强制重渲染请使用新的 --output-dir 重新请求实际页图')
            return host_preview(pptx, output, renderer, args, choice.get('preview_page'))
        environment = os.environ.get('EASY_PPT_RENDER_ENV') or platform.node() or sys.platform
        if expected and expected['environment'] != environment:
            raise ValueError('请在制作已选样板的执行环境运行预览')
        soffice=shutil.which('soffice') or shutil.which('libreoffice'); pdftoppm=shutil.which('pdftoppm')
        if not soffice or not pdftoppm: raise ValueError('actual PPTX preview requires a host renderer or LibreOffice/soffice and Poppler/pdftoppm')
        env=render_environment(output)
        office_env = libreoffice_environment(env)
        renderer=run_tool([soffice,'--version'],text=True,timeout=15,env=office_env).stdout
        renderer+=run_tool([pdftoppm,'-v'],text=True,timeout=15).stderr
        renderer+=repr((office_env.get('SAL_DISABLE_PRINTERLIST'), office_env.get('SAL_DISABLE_DEFAULTPRINTER')))
        renderer+=sys.platform
        config=Path(env.get('FONTCONFIG_FILE','__no_config__'))
        if config.is_file(): renderer+=sha(config.read_bytes().replace(escape(str(output/'font-cache')).encode(), b'FONT_CACHE'))
        fc=shutil.which('fc-list')
        if fc:
            fonts=run_tool([fc,'--format=%{file}:%{family}\n'],text=True,timeout=15,env=env).stdout
            renderer+='\n'.join(sorted(fonts.splitlines()))
        context = {'backend': 'libreoffice', 'environment': environment, 'signature': sha(renderer.encode())}
        if expected and context != expected:
            raise ValueError('渲染器版本或字体环境与已确认样板不一致')
        keys=page_keys(pptx,digest(context))
        chosen=selected_pages(args.pages, keys)
        cache_path=output/'render-cache.json'
        cache=json.loads(cache_path.read_text()) if cache_path.exists() else {}
        def valid(i):
            path=output/('page-%d.png'%i); record=cache.get(str(i),{})
            return path.exists() and record.get('key')==keys[i] and record.get('png_sha256')==sha(path.read_bytes())
        changed=[i for i in chosen if args.force or not valid(i)]
        if changed:
            with tempfile.TemporaryDirectory(prefix='easy-ppt-render-') as tmp:
                temp=Path(tmp)
                run_tool([soffice,'--headless','-env:UserInstallation='+(temp/'profile').as_uri(),
                                '--convert-to','pdf','--outdir',str(temp),str(pptx)],text=True,check=True,timeout=180,env=office_env)
                pdf=temp/(pptx.stem+'.pdf')
                if not pdf.exists(): raise ValueError('LibreOffice did not create PDF')
                for i in changed:
                    prefix=temp/('page-%d'%i)
                    run_tool([pdftoppm,'-png','-f',str(i),'-l',str(i),'-singlefile','-scale-to','1600',str(pdf),str(prefix)],check=True,timeout=90,env=env)
                    dest=output/(prefix.name+'.png'); shutil.move(str(prefix.with_suffix('.png')),dest)
                    cache[str(i)]={'key':keys[i],'png_sha256':sha(dest.read_bytes())}
        # Keep only records from this deck; old PNGs cannot appear in the new contact sheet.
        cache={str(i):cache[str(i)] for i in keys if str(i) in cache}
        cache_path.write_text(json.dumps(cache,indent=2)+'\n')
        fresh=[output/('page-%d.png'%i) for i in keys if valid(i)]
        if args.contact_sheet:
            sheet=Path(args.contact_sheet)
            if not sheet.is_absolute(): sheet=output/sheet
            contact_sheet(fresh,sheet)
            print('Contact sheet: '+str(sheet))
        write_json(output/'render-context.json', {'pptx':str(pptx),'renderer':context,'pptx_sha256':sha(pptx.read_bytes()),'pages':chosen})
        print('Rendered PNG pages: %s; reused: %s; PDF conversions: %d'%(','.join(map(str,changed)) or 'none',','.join(str(i) for i in chosen if i not in changed) or 'none',bool(changed)))
        return 0
    except (OSError,ValueError,subprocess.SubprocessError,zipfile.BadZipFile) as exc:
        print('ERROR: '+str(exc),file=sys.stderr); return 2


if __name__=='__main__': sys.exit(main())
