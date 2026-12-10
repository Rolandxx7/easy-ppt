"""Check model-authored ranking traceability, never calibrated semantic confidence."""
import copy
from pathlib import Path
import sys
import unittest
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from style_comparison import validate_style_selection


def manifest():
    pool=[]
    for i,confidence in enumerate((.7,.93,.88,.99,.81)):
        pool.append({'id':'style-'+str(i),'name':'项目视觉方案'+str(i),
                     'eligible':i!=3,'confidence':confidence,
                     'reason':'根据 P2 的流程关系与现场讲解条件作出的具体判断。',
                     'evidence':['P2 的多阶段流程','用户已说明现场讲解'],
                     'visual':{'typography':'本次字形层级 '+str(i),
                               'composition':'本次构图 '+str(i),'palette':'本次色彩角色 '+str(i),
                               'semantic_graphics':'以流程节点和责任分区表达 P2 信息，不复制解释段落。'},
                     'uncertainties':[]})
    return {'selection':{'method':'manuscript-top3','basis':'最新确认文稿与观看条件','pool':pool},
            'candidates':[{'style_id':pool[i]['id'],'name':pool[i]['name'],
                           'concept':{'message':'输入经过三次转换成为交付物',
                                      'primary_visual':'文稿、设计语言、可编辑对象的形态变化',
                                      'text_replaced':'用对象形态和阶段闸门替代重复的交付说明',
                                      'composition':'本轮构图 '+str(i),
                                      'distinctiveness':'本轮字形与空间组织 '+str(i)},
                           'sample_review':{'graphic_reading':'从内容输入读出设计再到可编辑交付',
                                            'hierarchy':'转变主图优先，阶段标签其次',
                                            'simplification':'已合并重复的确认说明', 'unresolved':[]}}
                          for i in (1,2,4)]}


class RankingTest(unittest.TestCase):
    def test_top_three_are_ranked_from_pool_and_constraints_override_score(self):
        info=validate_style_selection(manifest(),True)
        self.assertEqual(list(info),['style-1','style-2','style-4'])
        self.assertEqual(info['style-1']['rank'],1)
        self.assertNotIn('style-3',info)  # .99 but ineligible, never paper over a hard conflict

    def test_wrong_order_or_substituted_style_is_rejected(self):
        raw=manifest();raw['candidates'].reverse()
        with self.assertRaises(ValueError):validate_style_selection(raw,True)
        raw=manifest();raw['candidates'][2]={'style_id':'style-0','name':'项目视觉方案0'}
        with self.assertRaises(ValueError):validate_style_selection(raw,True)

    def test_scores_and_evidence_are_not_silently_invented(self):
        for score in (float('nan'),float('inf'),1.1,True,'0.9'):
            raw=manifest();raw['selection']['pool'][0]['confidence']=score
            with self.assertRaises(ValueError):validate_style_selection(raw,True)
        raw=manifest();raw['selection']['pool'][0]['evidence']=[]
        with self.assertRaises(ValueError):validate_style_selection(raw,True)

    def test_shared_graphics_principle_does_not_allow_duplicate_styles(self):
        raw=manifest();raw['selection']['pool'][0]['visual']=copy.deepcopy(raw['selection']['pool'][1]['visual'])
        with self.assertRaises(ValueError):validate_style_selection(raw,True)
        raw=manifest();del raw['selection']['pool'][0]['visual']['semantic_graphics']
        with self.assertRaises(ValueError):validate_style_selection(raw,True)

    def test_existing_reference_flow_can_skip_ranking_but_inference_cannot(self):
        self.assertEqual(validate_style_selection({'candidates':[]}),{})
        with self.assertRaises(ValueError):validate_style_selection({'candidates':[]},True)

    def test_ranked_samples_need_visual_concepts_and_resolved_actual_review(self):
        for key in ('concept','sample_review'):
            raw=manifest();del raw['candidates'][0][key]
            with self.assertRaises(ValueError):validate_style_selection(raw,True)
        raw=manifest();raw['candidates'][1]['sample_review']['unresolved']=['说明和主图重复']
        with self.assertRaises(ValueError):validate_style_selection(raw,True)


if __name__=='__main__':unittest.main()
