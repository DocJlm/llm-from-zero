"""Check Part X lessons 1009, 1010 against the reviewed version."""
from pathlib import Path
import json
import math
from part10_audit import sha,verify
from fractions import Fraction as F

REV='425d5e3515be055d3f4e398458b045e7d0771173'


def check(lab,site,z,files):
    assert lab['inMemory']
    board=lab['cases']
    assert json.loads(files['docs/.vitepress/theme/data/retained-scores.json'])==board
    assert len(lab['listings'])==3 and len(site['states'])==548
    saved='finetuning-experiments/labs/57-model-merging/results/reference-v1/'
    choice=z.read(saved+'validation/selection.json')
    held=z.read(saved+'holdout/holdout.json')
    assert sha(choice)==lab['merge']['choice'] and sha(held)==lab['merge']['held']
    assert choice==z.read(saved+'holdout/selection.json')
    val=json.loads(choice)
    h=json.loads(held)
    assert h['selection_sha256']==sha(choice) and h['gate_sha256']==sha(z.read(saved+'holdout/started.json'))
    assert h['selected_id']==val['selection']['selected_id']==lab['merge']['leaders'][0]
    assert len(lab['merge']['validation'])==17 and len(lab['merge']['counts'])==12
    assert len(board['cards'])==6
    for card in board['cards']:
        candidate=val['candidate_models'][card['key']]
        trace=candidate['recipe']['trace']
        assert F(trace['keep'])*9==card['keep']
        assert candidate['recipe']['lambda']==card['scale']
        for i,col in enumerate(card['cols']):
            assert col['values']==[row[i] for row in trace['trimmed_deltas']]
            assert col['n']==trace['columns'][i]['denominator']
            assert col['mass']==trace['columns'][i]['mass'] and col['delta']==trace['columns'][i]['result']
            assert candidate['parameters'][i]==col['weight']
            assert F(col['base'])+F(col['delta'])*F(card['scale'])==F(col['weight'])
    source=z.read('finetuning-experiments/labs/54-small-sft/outputs/comparison-v2/report.json')
    assert sha(source)==board['original']
    old=json.loads(source)['old_domain_probe']['models']
    ids=['original_Lab30_step60','shared_expanded_step0','selected_full_sequence','selected_assistant_only']
    assert len(board['probe'])==9 and len(old)==4
    for r in board['probe']:
        for key,position in [('start','before'),('stop','after')]:
            ref=old[ids[r[key]]][r['split']]
            assert abs(ref['mean_nll']-r[position])<1e-13 and ref['targets']==r['count']
            assert abs(math.fsum(x[position]*x['count'] for x in r['docs'])-ref['nll_sum'])<1e-9
        assert all(r[k]==sum(t[k] for t in r['docs']) for k in ('count','better','worse','same'))
    assert [r['better'] for r in board['probe'] if r['split']=='test']==[0,45,64]
    for width in [320,1280]:
        for px in [17,22]:
            expected=[[1009,'exercise',px==17]]
            for card in board['cards']:
                for i,v in enumerate(card['cols']):
                    expected.append([1009,'ties',card['key'],i,v['weight'],v['n']])
            expected.append([1010,'exercise',px==17])
            for item in board['probe']:
                for i,r in enumerate([item,*item['docs']],-1):
                    output=[str(r['count'])+' 个旧目标',*[str(r[k])+' 个' for k in ['better','worse','same']],
                            '%.6f → %.6f'%(r['before'],r['after'])]
                    expected.append([1010,'old',item['split'],item['stop'],i,output])
            assert [row[2:] for row in site['states'] if row[:2]==[width,px]]==expected


if __name__=='__main__':
    if not __debug__: raise ValueError('Enable assertions')
    verify(Path(__file__).resolve(),REV,[1009,1010],["tests/retained-scores.test.mjs","tests/course-directory.test.mjs","tests/lab-directory.test.mjs","tests/math-rendering.test.mjs"],check)
