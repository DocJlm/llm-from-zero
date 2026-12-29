"""Match 1402 objectives to the checked lesson, experiment and browser output."""
from fractions import Fraction as F
from pathlib import Path
import json
import math
from part10_audit import sha,verify

REV='3722abd686a97e6a6d9a1a193790d7ebde077645'
STEM='research/first-edition-review/part14b-goals-20261230'
TESTS=["tests/window-target.test.mjs","tests/course-directory.test.mjs","tests/lab-directory.test.mjs","tests/catalog-source-versions.test.mjs","tests/math-rendering.test.mjs"]


def check(lab,site,z,files):
    assert lab['helper']==sha(files['research/first-edition-review/part11_proof.py']) and lab['released']
    assert all(sha(z.read('evaluation-reliability/'+path))==value for path,value in lab['sources'].items())
    source='research/first-edition-review/part14-reader-replay-20261230'
    replay=json.loads(files[source+'.json'])
    assert replay['archive']==lab['archive'] and replay['pin']==lab['pin']
    assert replay['driver']==sha(files[source+'.py']) and replay['released']
    assert replay['tests']==8 and replay['reader']==sha(files['research/first-edition-review/part14-reader-check.py'])
    assert replay['manifest']==sha(files['research/first-edition-review/part14-bundle.json'])
    assert not site['errors'] and all(d==0 for *_,d in site['visits'])
    import re
    assert len(lab['sources'])==3 and lab['torch'].startswith('2.8.0')
    assert lab['example']['output']==['[0.693147, 4.158883] 1.213008','[0.693147, 4.158883] 2.426015']
    for key,v in lab['checks'].items():
        tag,m=key.split('-')
        total=7*int(m)*math.log(2)
        den=4*int(m) if tag=='index' else 2
        assert v['denominator']==den and math.isclose(v['total'],total) and math.isclose(v['mean'],total/den)
    folder='evaluation-reliability/labs/'
    small=json.loads(z.read(folder+'23-language-generation/validation/default/report.json'))
    large=json.loads(z.read(folder+'54-small-sft/outputs/comparison-v2/report.json'))
    assert not large['evaluation_history']['v2_is_first_blind_heldout']
    page=files[next(iter(lab['pages']))].decode()
    for key,row in lab['summary'].items():
        assert row==large['new_task'][key]['test']['assistant_NLL']
        assert all(str(x) in page for x in row.values())
    last=large['new_task']['selected_full_sequence']['test']['generation']['records'][-1]
    assert last['reference_original_string']=='零。' and last['new_token_ids']==[285] and not last['decoded_content']
    assert len(site['states'])==104 and len(site['links'])==2
    seen=set()
    for w,px,n,k,*data in site['states']:
        assert n==1402
        if k=='exercise':assert data==[px==17]
        elif k=='command':
            assert data[0]==0 and data[1] in page and sha((data[1]+'\n').encode())==lab['example']['sha256']
        else:
            stride,pos=map(int,k.split('-'))
            branch=small['windows']['stride_'+str(stride)]
            stat=branch['stats']
            target=branch['sequence'][pos]
            row=next((t for t in branch['rows'] if t['position']==pos),None)
            context='、'.join(row['context']).replace('<BOS>','BOS') if row else '无前一格'
            loss=f"{row['nll']:.6f}" if row else '漏计'
            assert (row is None)==(stride==4 and pos in [4,8])
            bpb='不报告' if stride==4 else f"{stat['bits_per_byte']:.6f}"
            assert data==[[f'位置 {pos}，{target}',f'{stride} 格',f'{pos} · {target}',context,loss,
                           f"{stat['valid_tokens']} / 8",f"{stat['perplexity']:.6f}",bpb]]
        seen.add((w,px,k))
    assert len(seen)==104


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    verify(Path(__file__).resolve(),REV,[1402],TESTS,check)
