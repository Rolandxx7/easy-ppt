"""Keep provisional styles separate from a recorded visual choice.

The agent must supply the actual visual-stage reply or explicit visual delegation.
This validates scope, freshness and binding, not the truth of a conversation quote.
"""
from pathlib import Path
from .contract import digest, read_json


def content_basis(raw, base):
    # A candidate may change composition while preserving exactly the same
    # information. The chosen design is separately bound by its sample lock.
    import copy
    pages=[]
    for page in raw['pages']:
        value=copy.deepcopy({k:v for k,v in page.items() if k not in ('design','role','page_style')})
        if 'canvas' in value:
            value['canvas']={'semantic_objects':[{k:v for k,v in o.items() if k in ('id','ref','refs','text','data','rows','path','from','to','arrow')} for o in value['canvas']['objects'] if not o.get('decorative',False)]}
        if 'compose' in value:
            value['compose'].pop('regions',None)
            for component in value['compose']['components'].values():
                for key in ('layout','focus','style'):component.pop(key,None)
        pages.append(value)
    return digest({'outline_sha256': digest((Path(base)/raw['outline']).read_bytes()),
                   'pages': pages})


def validate_selection(raw, theme, base):
    if raw.get('version') != 3:
        return  # Existing version-2 projects retain their original contract.
    choice = raw.get('style_selection')
    if not isinstance(choice, dict) or choice.get('status') != 'confirmed':
        raise ValueError('风格尚未确认：先确认整套 PPT 的文字全局风格方案；仅确认文稿不能生成全稿。用 confirm_style.py --text 记录实际选择，明确代选授权可加 --delegate。')
    if choice.get('scope') != 'visual-style' or choice.get('method') not in ('text-choice', 'user-choice', 'user-reference', 'delegated'):
        raise ValueError('确认记录必须针对视觉风格；文稿确认、预览点击和默认参数不是风格确认')
    if not isinstance(choice.get('evidence'), str) or not choice['evidence'].strip():
        raise ValueError('缺少用户实际风格选择或明确视觉代选授权的依据')
    if choice.get('theme_sha256') != digest(theme):
        raise ValueError('风格参数已变化：核对原全局方案与实际授权并更新记录，不能沿用过期参数确认；只有改变已选整体风格且未获授权时才重新询问用户')
    sample = raw.get('approved_sample')
    if choice['method'] == 'text-choice':
        if any(not isinstance(choice.get(key),str) or not choice[key].strip() for key in ('name','description')):
            raise ValueError('文字全局风格选择需要方案名称与实际描述')
        if sample or any(key in choice for key in ('sample_lock_sha256','preview_renderer','preview_page','index_sha256')):
            raise ValueError('文字全局风格选择不绑定代表页样板或预览；旧样板文件可保留，当前输入须解除样板绑定')
    if choice['method'] in ('user-choice','user-reference') and not sample:
        raise ValueError('用户选择须绑定实际选中的样板，不能把试做完成当成确认')
    if sample:
        path = Path(base) / sample
        if not path.is_file() or choice.get('sample_lock_sha256') != digest(path.read_bytes()):
            raise ValueError('选定样板锁已变化或未绑定；不能替换样板后沿用原确认')
    elif choice.get('sample_lock_sha256'):
        raise ValueError('原确认关联的样板已被移除')


def validate_lock(spec, theme, scenes, base, runtime):
    if not spec.get('approved_sample'):
        return
    lock = read_json(Path(base) / spec['approved_sample'])
    sample = next((s for s in scenes if s['id'] == lock.get('page')), None)
    if not sample or sample['sha256'] != lock.get('scene_sha256') or digest(theme) != lock.get('theme_sha256') or runtime != lock.get('runtime_sha256'):
        raise ValueError('选定样板的内容、实现或风格发生变化；保留原锁并重新出样板，不能静默覆盖')
