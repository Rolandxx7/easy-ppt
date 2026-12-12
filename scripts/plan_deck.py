#!/usr/bin/env python3
"""Model-facing content scaffold, executable styles and design inspection."""
import argparse
import json
import sys
from pathlib import Path
from easy_ppt.contract import source_units,write_json
from easy_ppt.planning import scaffold,PAYLOADS
from easy_ppt.design_style import LANGUAGES,style_document


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('content',nargs='?');p.add_argument('--init',metavar='OUTLINE');p.add_argument('--output')
    p.add_argument('--no-cover',action='store_true');p.add_argument('--catalog',action='store_true')
    p.add_argument('--write-style',choices=list(LANGUAGES));p.add_argument('--pages')
    args=p.parse_args(argv)
    try:
        if args.catalog:
            print(json.dumps({'languages':{k:v[2] for k,v in LANGUAGES.items()},'content_types':list(PAYLOADS),
                 'minimal_item':{'ref':1,'label':'短标签','detail':'保留必要事实和限定条件'},
                 'rule':'只写一类真实内容关系；程序决定 recipe/relation/composition/role/坐标。points 不表示先后；步骤必须用 steps。'},ensure_ascii=False,indent=2));return 0
        if args.write_style:
            if not args.output:p.error('--write-style 需要 --output style.md')
            path=Path(args.output)
            if path.exists():raise ValueError('不覆盖已有风格规范，请使用新路径或按已有授权编辑原文')
            path.parent.mkdir(parents=True,exist_ok=True);path.write_text(style_document(args.write_style),encoding='utf-8');print(path);return 0
        if args.init:
            if not args.output:p.error('--init 需要 --output content.json')
            outline=Path(args.init).resolve();out=Path(args.output).resolve()
            if out.exists():raise ValueError('不覆盖已有内容规格，请编辑原文件或使用新路径')
            import os
            value=scaffold(os.path.relpath(outline,out.parent).replace('\\','/'),source_units(outline),not args.no_cover)
            write_json(out,value)
            print('已从确认稿生成保守内容草案。模型需检查关系并选择 pairs/steps/chart 等真实类型，再运行 --preflight；不会自动把并列内容改成流程。\n'+str(out));return 0
        if not args.content:p.error('需要 content.json 或 --init/--catalog/--write-style')
        from build_deck import prepare
        _,_,theme,scenes,warnings=prepare(args.content,args.pages)
        result={'language':theme.get('design',{}).get('language'),'pages':[{'id':s['id'],'recipe':s['recipe'],'relation':s['relation'],
                'decision':s.get('design_decision'),'objects':len(s['nodes'])} for s in scenes],'review':warnings}
        print(json.dumps(result,ensure_ascii=False,indent=2));return 0
    except (OSError,ValueError,KeyError,TypeError) as e:print('ERROR: '+str(e),file=sys.stderr);return 2


if __name__=='__main__':sys.exit(main())
