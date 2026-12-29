"""Bind the 1001–1003 ledger to the frozen tokenizer, reader reports and visible scores."""
from pathlib import Path
from importlib import import_module
import json
import math
from part10_audit import verify,sha

REV='6cd8b81ec7904d2b9cc4c1ea708d0cb166d6f8b6'
PREFIX='research/first-edition-review/part10a-goals-20261229'
THEME='docs/.vitepress/theme/'


def check(lab,site,z,files):
    replay=import_module('part10-replay-20261229')
    old,_=replay.frozen()
    replay.verify(json.loads(files['research/first-edition-review/part10-replay-20261229.json']),old)
    tk=files[PREFIX+'-tokens.json']
    t=json.loads(tk)
    assert sha(tk)==lab['tokenizer'] and t['driver']==sha(files[PREFIX+'-tokens.py'])
    assert t['page']==lab['pages']['docs/zh-cn/course/10-finetuning/chat-templates-and-labels.md']
    assert t['boundaries']==sha(files[THEME+'data/answer-boundaries.json'])
    assert t['released'] and t['transformers']=='4.57.6'
    assert len(t['blocks'])==9 and len(lab['listings'])==5
    assert len(t['prefix'])==16 and t['mismatch']==1 and t['before'][1]==8948
    assert t['full'][:16]==t['prefix'] and t['prefix'][1]==872
    assert t['oldTargets']==list(range(17,27)) and t['newTargets']==[24,25,26]
    assert lab['released'] and lab['training']['steps83to85']==[[19,13,0,21],[7,17,23,11],[9,13,4,20]]
    assert lab['positions']==[[],[],[[1,3]],[[1,3],[2,4]],[[1,3],[2,4]]]
    for row,expected in zip(lab['reductions'],[[-.1,-.1],[1/15,-.1]],strict=True):
        assert max(abs(a-b) for a,b in zip(row,expected,strict=True))<1e-14
    cases=lab['cases']
    assert cases==json.loads(files[THEME+'data/sft-answers.json'])
    raw=z.read('finetuning-experiments/labs/54-small-sft/outputs/comparison-v2/report.json')
    assert sha(raw)==cases['report']
    ref=json.loads(raw)
    data=cases['answers']
    assert len(data)==12 and sum(bool(x['missing']) for x in data)==6
    for i,name in enumerate(['shared_expanded_step0','selected_full_sequence','selected_assistant_only']):
        test=ref['new_task'][name]['test']
        for row,item in zip(data,test['generation']['records'],strict=True):
            model=row['models'][i]
            assert row['reference']==item['reference_original_string'] and row['targets']==item['reference_mapped_ids']
            assert [model['text'],model['invalid'],model['stop']]==[item['decoded_content'],item['invalid_protocol_or_UNK_content'],item['stopped_on_EOT']]
        for label,part in [('eot',slice(-1,None)),('content',slice(-1))]:
            vals=[v for r in data for v in r['models'][i]['nll'][part]]
            assert len(vals)==test['assistant_NLL'][label+'_targets']
            assert abs(math.fsum(vals)-test['assistant_NLL'][label+'_nll_sum'])<1e-11
    assert len(site['states'])==308
    for width in (320,1280):
        for px in (17,22):
            expected=[[1001,'exercise',px==17],[1002,'exercise',px==17]]
            for drop in (False,True):
                for limit in range(1,14):
                    expected.append([1002,'cut',drop,limit,[i for i in (5,6,11,12) if i<limit and (not drop or i%2)]])
            for j,r in enumerate(json.loads(files[THEME+'data/answer-boundaries.json'])):
                n=len(r['before'])
                stable=r['before']==r['together'][:n]
                expected.append([1002,'split',j,'前缀编号相同' if stable else '前缀编号变了',len(r['together'])-n])
            for later in (False,True):
                for think in (False,True):
                    for drop in (False,True):
                        expected.append([1002,'span',later,think,drop,(3 if later else 6 if think else 10)-drop])
            expected.append([1003,'exercise',px==17])
            for group in ('all','known','missing'):
                subset=[r for r in data if group=='all' or bool(r['missing'])==(group=='missing')]
                for name,sl in [('all',slice(None)),('content',slice(-1)),('end',slice(-1,None))]:
                    means=[]
                    for k in range(3):
                        terms=[v for row in subset for v in row['models'][k]['nll'][sl]]
                        means.append('%.6f'%(math.fsum(terms)/len(terms)))
                    expected.append([1003,'scores',group,name,len(terms),means])
                    if name=='content':
                        for k,row in enumerate(subset):
                            expected.append([1003,'answer',group,k,row['question'],[s['text'] or '〈空〉' for s in row['models']]])
            assert expected==[s[2:] for s in site['states'] if s[:2]==[width,px]]


if __name__=='__main__':
    if not __debug__: raise ValueError('Enable assertions')
    verify(Path(__file__).resolve(),REV,[1001,1002,1003],["tests/sft-answers.test.mjs","tests/answer-boundaries.test.mjs","tests/assistant-targets.test.mjs","tests/course-directory.test.mjs","tests/lab-directory.test.mjs","tests/math-rendering.test.mjs","tests/reading-position.test.mjs","tests/finetuning-prefix.test.mjs"],check)
