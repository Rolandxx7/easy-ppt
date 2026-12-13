#!/usr/bin/env python3
"""Model-facing content scaffold, executable styles and design inspection."""
import argparse
import json
import sys
from pathlib import Path
from easy_ppt.contract import source_units
from easy_ppt.planning import scaffold,PAYLOADS
from easy_ppt.design_style import LANGUAGES,style_document
from easy_ppt.visuals import icon_catalog
from easy_ppt.page_design import LAYOUTS,VISUALS
from easy_ppt.document import read_input,write_input,style_config


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('content',nargs='?');p.add_argument('--init',metavar='OUTLINE');p.add_argument('--output')
    p.add_argument('--no-cover',action='store_true');p.add_argument('--catalog',action='store_true')
    p.add_argument('--write-style',choices=list(LANGUAGES));p.add_argument('--pages')
    p.add_argument('--merge',metavar='CONTENT_JSON',help='将旧内容输入与其风格参数合入新的 style.md')
    args=p.parse_args(argv)
    try:
        if args.catalog:
            print(json.dumps({'languages':{k:v[2] for k,v in LANGUAGES.items()},'content_types':list(PAYLOADS),
                 'minimal_item':{'ref':1,'label':'短标签','detail':'保留必要事实和限定条件'},
                 'icons':sorted(icon_catalog()),
                 'regions':{'containers':['row','column'],'leaf':{'type':'component','component':'main'},'column_sizing':['weighted','content'],'fit':['strict','min-content'],'reference':'references/region-composition.md'},
                 'page_roles':['cover','content','section','ending'],'page_layouts':LAYOUTS,'visual_kinds':sorted(VISUALS),
                 'page_design':{'message':'本页要让观众理解的内容','layout':'focus-left','focus':1,
                                'visual':{'kind':'text','basis':'重点与必要说明，以文字表达，不添加无依据关系'}},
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
            value=scaffold(os.path.relpath(outline,out.parent).replace('\\','/'),source_units(outline),not args.no_cover)
            if out.suffix.lower() in ('.md','.markdown'):value['style']={'language':'editorial','density':'comfortable'}
            write_input(out,value)
            print('已生成内容草案，逐页 design 为 pending。模型需判断关系、表达目标、具体构图与视觉载体，再预检和出样；不能把草案直接作为正式设计。\n'+str(out));return 0
        if not args.content:p.error('需要 style.md 或 --init/--catalog/--merge')
        from build_deck import prepare
        _,_,theme,scenes,warnings=prepare(args.content,args.pages)
        result={'language':theme.get('design',{}).get('language'),'pages':[{'id':s['id'],'recipe':s['recipe'],'relation':s['relation'],
                'design':s.get('design',{'status':'pending'}),'bindings':s.get('design_bindings'),
                'decision':s.get('design_decision'),'design_risks':s.get('design_risks',[]),'objects':len(s['nodes'])} for s in scenes],'review':warnings}
        print(json.dumps(result,ensure_ascii=False,indent=2));return 0
    except (OSError,ValueError,KeyError,TypeError) as e:print('ERROR: '+str(e),file=sys.stderr);return 2


if __name__=='__main__':sys.exit(main())
