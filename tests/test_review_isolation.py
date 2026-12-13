"""Exercise OS denial, immutable baseline verification and retained review receipts."""
import copy
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'scripts'))
from build_deck import main as build
from easy_ppt.document import write_input
from easy_ppt.contract import write_json,read_json
from easy_ppt.isolation import run_isolated,sandbox_command
from review_gate import seal_review,produce,verify,check_seal,record_judgement,DIMENSIONS

SUPPORTED=sys.platform=='darwin' and shutil.which('sandbox-exec') or sys.platform.startswith('linux') and shutil.which('bwrap')


class IsolationCommandTest(unittest.TestCase):
    def test_missing_backend_never_runs_without_isolation(self):
        with patch('easy_ppt.isolation.shutil.which',return_value=None),self.assertRaisesRegex(ValueError,'不会退化'):sandbox_command(['true'],['/tmp/test'],backend='bubblewrap')
    def test_protected_and_writable_paths_cannot_overlap(self):
        with self.assertRaises(ValueError):sandbox_command(['true'],['/tmp/a'],['/tmp/a/store'])
    def test_linux_command_uses_existing_namespace_tool(self):
        with patch('easy_ppt.isolation.shutil.which',return_value='/usr/bin/bwrap'):
            cmd=sandbox_command(['python','main.py'],['/work'],['/review'],backend='bubblewrap')
        self.assertIn('--unshare-all',cmd);self.assertIn('--ro-bind',cmd);self.assertIn('--die-with-parent',cmd);self.assertEqual(cmd[-2:],['python','main.py'])


@unittest.skipUnless(SUPPORTED,'OS sandbox backend unavailable')
class ReviewIsolationTest(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name);self.project=self.root/'project';self.project.mkdir();self.store=self.root/'trusted'
        self.outline=self.project/'outline.md';self.outline.write_text('## P1 原始要求\n必要事实必须保留。\n')
        self.raw={'version':3,'outline':'outline.md','style':{'language':'editorial'},'pages':[{'id':'P1','claim':{'ref':1,'text':'必要事实必须保留。'},'design':{'message':'明确要求','layout':'claim','visual':{'kind':'text','basis':'一句必要事实'}}}]}
        write_input(self.project/'style.md',self.raw);self.req=self.root/'requirements.json';write_json(self.req,{'version':1,'page_count':1,'required_text':{'P1':['必要事实必须保留。']},'comparison':{'key_pages':[1]}})
        self.assertEqual(build([str(self.project/'style.md'),'--pages','1','--output',str(self.project/'deck.pptx')]),0)
        seal_review(self.store,self.outline,self.req)
    def test_real_process_cannot_write_baseline_checker_or_receipt_but_can_write_project(self):
        target=self.store/'original-outline.md';checker=self.store/'runtime/scripts/check_deck.py';outside=self.root/'outside.txt'
        code='''from pathlib import Path
for p in %r:
 try:Path(p).write_text('tamper');raise RuntimeError('unexpected write')
 except OSError:pass
try:Path(%r).read_text();raise RuntimeError('unexpected read')
except OSError:pass
Path('allowed.txt').write_text('ok')
'''%([str(target),str(checker),str(outside)],str(target))
        status,run=produce(self.store,self.project,[sys.executable,'-c',code]);self.assertEqual(status,0,(run/'stderr.log').read_text());self.assertEqual((self.project/'allowed.txt').read_text(),'ok');self.assertFalse(outside.exists());check_seal(self.store)
    def test_archived_project_is_checked_using_frozen_runtime(self):
        result,run=verify(self.store,self.project,'style.md','deck.pptx',sample=True,render=False)
        self.assertTrue(result['ok'],result);self.assertEqual(result['aesthetic_acceptance'],'pending-user-review');self.assertTrue((run/'receipt.json').exists());self.assertFalse(result['rendered'])
        with self.assertRaises(FileExistsError):
            from review_gate import exclusive_json
            exclusive_json(run/'receipt.json',{})
    def test_rebuilt_but_changed_original_manuscript_is_rejected_independently(self):
        self.outline.write_text('## P1 原始要求\n必要事实必须保留。\n新增未经确认的条件。\n');raw=copy.deepcopy(self.raw);raw['pages'][0]['notes']=[{'ref':2,'text':'新增未经确认的条件。'}];write_input(self.project/'style.md',raw)
        self.assertEqual(build([str(self.project/'style.md'),'--pages','1','--output',str(self.project/'deck.pptx')]),0)
        result,run=verify(self.store,self.project,'style.md','deck.pptx',sample=True,render=False)
        self.assertFalse(result['ok']);self.assertIn('原始文稿与冻结基线不同',result['errors']);self.assertTrue((run/'receipt.json').exists())
    def test_producer_cannot_replace_seal_and_modified_verifier_fails_closed(self):
        p=self.store/'runtime/scripts/check_deck.py';p.chmod(0o644);p.write_text('# altered')
        with self.assertRaisesRegex(ValueError,'冻结验收器已变化'):check_seal(self.store)
    def test_external_assets_and_absolute_paths_are_not_accepted(self):
        raw=copy.deepcopy(self.raw);raw['outline']=str(self.outline);write_input(self.project/'style.md',raw)
        with self.assertRaisesRegex(ValueError,'相对路径'):verify(self.store,self.project,'style.md','deck.pptx',sample=True,render=False)
    def test_unrendered_sample_cannot_receive_aesthetic_pass(self):
        result,run=verify(self.store,self.project,'style.md','deck.pptx',sample=True,render=False)
        judgement=self.root/'judgement.json';write_json(judgement,{'dimensions':{d:'A' for d in DIMENSIONS},'key_pages':{'1':'A'},'evidence':'Synthetic unit fixture, not a user visual acceptance.'})
        record=read_json(record_judgement(self.store,run.name,judgement));self.assertFalse(record['meets_fixed_criteria'])

    def test_asset_relocation_preserves_source_but_rejects_contract_tampering(self):
        from PIL import Image
        Image.new('RGB',(160,90),'white').save(self.project/'evidence.png')
        raw=copy.deepcopy(self.raw);p=raw['pages'][0];p.pop('claim');p['evidence']={'image':{'ref':1,'path':'evidence.png'},'points':[{'ref':1,'text':'必要事实必须保留。'}]};p['design'].update(layout='image-left',visual={'kind':'image','refs':[1]});write_input(self.project/'style.md',raw)
        self.assertEqual(build([str(self.project/'style.md'),'--pages','1','--output',str(self.project/'deck.pptx')]),0)
        result,run=verify(self.store,self.project,'style.md','deck.pptx',sample=True,render=False);self.assertTrue(result['ok'],result)
        contract=self.project/'deck.contract.json';value=read_json(contract);value['scenes'][0]['nodes'][-1]['box'][0]+=20;write_json(contract,value)
        result,_=verify(self.store,self.project,'style.md','deck.pptx',sample=True,render=False);self.assertFalse(result['ok']);self.assertTrue(any('冻结场景' in e for e in result['errors']))

    def test_native_chart_values_match_integer_source_numbers(self):
        self.outline.write_text('## P1 演示数据\n甲为12项，乙为8项。\n')
        raw=copy.deepcopy(self.raw);p=raw['pages'][0];p.pop('claim');p['chart']={'ref':1,'type':'column','categories':['甲','乙'],'series':[{'name':'需求','values':[12,8]}],'unit':'项'};p['design'].update(layout='chart',visual={'kind':'chart','refs':[1]});write_input(self.project/'style.md',raw)
        write_json(self.req,{'version':1,'page_count':1,'required_text':{'P1':['演示数据']}});store=self.root/'numeric-trusted';seal_review(store,self.outline,self.req)
        self.assertEqual(build([str(self.project/'style.md'),'--pages','1','--output',str(self.project/'deck.pptx')]),0)
        result,_=verify(store,self.project,'style.md','deck.pptx',sample=True,render=False);self.assertTrue(result['ok'],result)

    def test_production_timeout_keeps_failure_receipt(self):
        status,run=produce(self.store,self.project,[sys.executable,'-c','import time;time.sleep(10)'],timeout=.1)
        self.assertEqual(status,124);self.assertTrue((run/'receipt.json').exists());self.assertIn('TimeoutExpired',(run/'stderr.log').read_text())
