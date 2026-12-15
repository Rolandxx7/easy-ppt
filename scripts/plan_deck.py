#!/usr/bin/env python3
"""Model-facing content scaffold, executable styles and design inspection."""
import argparse
import json
import sys
from pathlib import Path
from easy_ppt.contract import source_units
from easy_ppt.planning import scaffold,source_draft,PAYLOADS
from easy_ppt.design_style import LANGUAGES,style_document
from easy_ppt.visuals import icon_catalog
from easy_ppt.page_design import LAYOUTS,VISUALS
from easy_ppt.document import read_input,write_input,style_config


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('content',nargs='?');p.add_argument('--init',metavar='OUTLINE');p.add_argument('--output')
    p.add_argument('--semantic-scaffold',action='store_true',help='compatibility: prefill semantic content instead of a source-only design draft')
    p.add_argument('--native-catalog',action='store_true',help='show native authoring primitives and Office shape names')
    p.add_argument('--no-cover',action='store_true');p.add_argument('--catalog',action='store_true')
    p.add_argument('--write-style',choices=list(LANGUAGES));p.add_argument('--pages')
    p.add_argument('--merge',metavar='CONTENT_JSON',help='将旧内容输入与其风格参数合入新的 style.md')
    p.add_argument('--fonts',action='store_true',help='list installed fonts the deck may use')
    args=p.parse_args(argv)
    try:
        if args.fonts:
            from easy_ppt.themes import available_fonts,covers_cjk
            names=sorted(available_fonts())
            print(json.dumps({'count':len(names),'chinese':sorted(n for n in names if covers_cjk(n)),
                              'display_latin':[n for n in names if not covers_cjk(n)],
                              'usage':'style.overrides.display_font or a text object\'s font; a Latin-only face keeps Chinese glyphs on the deck font'},ensure_ascii=False,indent=2));return 0
        if args.native_catalog:
            from pptx.enum.shapes import MSO_SHAPE
            from easy_ppt.canvas import TYPES,ROLES
            print(json.dumps({'types':sorted(TYPES),'text_roles':sorted(ROLES),'coordinates':'relative percentages in assigned frame','native_shapes':list(MSO_SHAPE.__members__),'authoring_guide':'references/authored-pages.md'},ensure_ascii=False,indent=2));return 0
        if args.catalog:
            print(json.dumps({'languages':{k:v[2] for k,v in LANGUAGES.items()},'content_types':list(PAYLOADS),
                 'global_style':{'default':'text description confirmed with confirm_style.py --text','languages':'implementation seeds, not fixed user-facing choices','samples':'optional, only when explicitly requested'},
                 'authoring':'Start with page job and visible evidence; canvas is a complete native page source, templates are optional helpers.',
                 'minimal_item':{'ref':1,'label':'短标签','detail':'保留必要事实和限定条件'},
                 'icons':sorted(icon_catalog()),
                 'regions':{'containers':['row','column'],'leaf':{'type':'component','component':'main'},'column_sizing':['weighted','content'],'fit':['strict','min-content'],'reference':'references/region-composition.md'},
                 'page_roles':['cover','content','section','ending'],'page_layouts':LAYOUTS,'visual_kinds':sorted(VISUALS),
                 'page_design':{'message':'本页要让观众理解的内容','layout':'focus-left','focus':1,
                                'visual':{'kind':'text','basis':'重点与必要说明，以文字表达，不添加无依据关系'},
                                'carrier':'graphic','anchor':'<画面中承担视觉重心的对象 id>'},
                 'visual_discipline':{'status':'on by default; --no-strict opts out',
                                'carrier':'正文页声明 graphic 时须有达到正文尺度的真实 path/chart/table/image、宿主提供的配图，或原生节点连线图；图标不论大小只作标识，没有连线的面板须承载至少 16 字的内容才算载体，否则声明 text 并写明 basis',
                                'anchor':'每页声明并落一个 display 级对象（真实数值/关键词/主图）；编号标签不计入',
                                'motif':'style 可声明 motif（origin/bands/type_scale/page_number/header_rule），全稿复用统一网格；frame:page 内容页自动带页脚与页码',
                                'type_floor':'对象 size 不低于本稿该角色字阶的 85%；说明文字（caption）不低于约 14px、代码不低于约 16px',
                                'repeat_basis':'连续三页构图相同时阻断；内容确属可比时在任一页 design.repeat_basis 写明依据',
                                'footer':'design.footer=false 可关闭内容页自动页脚',
                                'empty_frame':'不小于页面 2% 的 shape/path 轮廓里没有文字或图形时阻断；有意为之须标 decorative',
                                'image_plan':'outline.md 用「配图：画什么」写明哪几页要图（全稿不配图则在首页前写「配图：无（原因）」）；写了要图的页没有 image 对象即阻断。取图顺序：用户素材 → 宿主生图 → 图片检索 → 原生图形',
                                'strict_gate':'build_deck.py / check_deck.py 默认在写文件前硬阻断以上各项，--no-strict 显式关闭；门禁状态写入 contract 与 PPTX，交付检查据此拒绝未经门禁生成的成品',
                                'image_origin':'每个 image 对象写 origin：{"kind":"user"} / {"kind":"generated"} / {"kind":"searched","url":"原地址"}；检索图必须带原网址，缺失时阻断 image-origin-missing；检查报告 images 列出来源，整稿无图时给出须转告用户的 notice'},
                 'icon_rule':'模型按语义显式填写 icon；省略表示不用，程序不按关键词补选。同组同级条目全部指定或全部省略。',
                 'rule':'模型选真实关系及逐页 design；程序执行指定构图并计算坐标，放不下时报错。正式交付要求每页完整 design。points 不表示先后。'},ensure_ascii=False,indent=2));return 0
        if args.write_style:
            if not args.output:p.error('--write-style 需要 --output style.md')
            path=Path(args.output)
            if path.exists():raise ValueError('不覆盖已有风格规范，请使用新路径或按已有授权编辑原文')
            path.parent.mkdir(parents=True,exist_ok=True);path.write_text(style_document(args.write_style),encoding='utf-8');print(path);return 0
        if args.merge:
            if not args.output:p.error('--merge 需要 --output style.md')
            source=Path(args.merge).resolve();out=Path(args.output).resolve()
            if out.exists():raise ValueError('不覆盖已有设计规范，请使用新路径')
            if out.suffix.lower() not in ('.md','.markdown'):raise ValueError('合并输出须为 Markdown')
            value=read_input(source)
            if value.get('version')!=3:raise ValueError('合并入口用于 version:3 输入')
            value['style']=style_config(value.get('style',{'language':'editorial'}),source.parent)
            import os
            def rebase(item):
                if isinstance(item,dict):
                    return {k:(os.path.relpath((source.parent/v).resolve(),out.parent).replace('\\','/')
                               if k in ('outline','approved_sample','image','path') and isinstance(v,str) else rebase(v)) for k,v in item.items()}
                if isinstance(item,list):return [rebase(v) for v in item]
                return item
            write_input(out,rebase(value));print('已合并为单一设计输入；保留旧文件和确认基准：'+str(out));return 0
        if args.init:
            if not args.output:p.error('--init 需要 --output style.md')
            outline=Path(args.init).resolve();out=Path(args.output).resolve()
            if out.exists():raise ValueError('不覆盖已有内容规格，请编辑原文件或使用新路径')
            import os
            relative=os.path.relpath(outline,out.parent).replace('\\','/')
            value=scaffold(relative,source_units(outline),not args.no_cover) if args.semantic_scaffold else source_draft(relative,source_units(outline))
            if out.suffix.lower() in ('.md','.markdown'):value['style']={'language':'editorial','density':'comfortable'}
            write_input(out,value)
            message=('已生成兼容语义草案；关系和逐页设计仍需依据材料核对。' if args.semantic_scaffold else '已生成来源清单，未预选页面排法。文字全局方案选定后用 confirm_style.py --text 记录，再完成逐页实际设计并替换 draft；来源清单不可渲染。')
            print(message+'\n'+str(out));return 0
        if not args.content:p.error('需要 style.md 或 --init/--catalog/--merge')
        from build_deck import prepare
        _,_,theme,scenes,warnings=prepare(args.content,args.pages)
        result={'language':theme.get('design',{}).get('language'),'pages':[{'id':s['id'],'recipe':s['recipe'],'relation':s['relation'],
                'design':s.get('design',{'status':'pending'}),'bindings':s.get('design_bindings'),
                'decision':s.get('design_decision'),'design_risks':s.get('design_risks',[]),'objects':len(s['nodes'])} for s in scenes],'review':warnings}
        print(json.dumps(result,ensure_ascii=False,indent=2));return 0
    except (OSError,ValueError,KeyError,TypeError) as e:print('ERROR: '+str(e),file=sys.stderr);return 2


if __name__=='__main__':sys.exit(main())
