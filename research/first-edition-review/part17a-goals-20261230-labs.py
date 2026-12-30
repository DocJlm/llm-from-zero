from importlib import import_module
from pathlib import Path
from fractions import Fraction as F
import json,re
from part11_proof import ROOT,HERE,sha,digest,read,save,run

SELF=Path(__file__).resolve()
PAGE='docs/zh-cn/course/17-independent-research/formulating-research-questions.md'
if not __debug__:raise ValueError('Enable assertions')
page=(ROOT/PAGE).read_text('utf8')

from tempfile import TemporaryDirectory
from itertools import product
from collections import Counter
import sys,subprocess,shlex
from part11_proof import *
from io import BytesIO
from zipfile import ZipFile
pin='e6dce60cbf23accae5934564488274f5975f4516'
packages=['docs/public/labs/115-research-question/research-question-v1.zip','docs/public/labs/weight-reversal/weight-reversal.zip']
def get(i):
 p=packages[i]
 b=git(pin,p)
 assert sha(b)+'  '+p[12:] in git(pin,'docs/public/labs/archive-checksums.txt').decode().splitlines()
 return ZipFile(BytesIO(b))

lab='labs/115-research-question/'
archives=[]
cases=read(ROOT/'docs/.vitepress/theme/data/research-question-examples.json')
for v in cases['sources']:
    assert digest(ROOT/v['path'])==v['sha256']
card=read(ROOT/lab/'study-question-v1.json')
assert card['status']=='design_only' and not card['model_execution'] and card['actual_results'] is None
examples=re.findall('^python .+$',page,re.M)
assert len(examples)==3
def call(name,*args):
    out=subprocess.run([sys.executable,'-B','-S','-X','utf8',lab+name+'.py',*args],cwd=work,timeout=70,capture_output=True)
    if out.returncode:raise RuntimeError(out.stderr.decode('utf8','replace')[-410:])
    return out
for i,key in enumerate(packages):
    with TemporaryDirectory(dir=ROOT/'tmp',prefix='questions155-') as name:
        work=Path(name).resolve()
        hashes={}
        with get(i) as z:
            keys=z.namelist()
            assert len(set(keys))==len(keys)==[9,7][i]
            raw=git(pin,key)
            archives.append(dict(path=key,bytes=len(raw),sha256=sha(raw),entries=len(keys)))
            for k in keys:
                assert '..' not in k and '//' not in k and re.fullmatch('[-a-zA-Z0-9_./]+',k)
                if i:assert k.startswith('weight-reversal/')
                rel=k.split('/',1)[1] if i else k
                dst=work/rel
                assert dst.resolve().is_relative_to(work) and not dst.exists()
                dst.parent.mkdir(parents=True,exist_ok=True)
                dst.write_bytes(z.read(k))
                if rel.startswith(lab):assert digest(ROOT/rel)==digest(dst)
                hashes[rel]=digest(dst)
        if i==0:
            proc=call('test_summary_v1')
            assert b'Ran 8 tests' in proc.stderr and b'OK' in proc.stderr
            args=['--input',lab+'author-cases-v1.json','--output',lab+'results/my-count']
            assert examples[0]=='python -X utf8 '+lab+'summarize_v1.py '+' '.join(args)
            result=json.loads(call('summarize_v1',*args).stdout)
            assert read(work/args[3]/'report.json')==result and read(work/args[3]/'input.json')==cases['input']
            assert (result['question_weighted_difference'],result['equal_parent_difference'])==('3/8','1/3')
            assert result['conditions']['B']['success_given_complete']=='6/7'
            states={}
            for key,state,success in [('timeout','timeout',None),('not_run','not_run',None),('success','complete',True),('failure','complete',False)]:
                change=read(work/args[1])
                assert change['cases'][5]['B']==dict(state='timeout',success=None)
                change['cases'][5]['B']=dict(state=state,success=success)
                (work/'copy.json').write_text(json.dumps(change),'utf8')
                v=json.loads(call('summarize_v1','--input','copy.json','--output','case-'+key).stdout)
                states[key]=[v['question_weighted_difference'],v['equal_parent_difference'],v['difference_bounds']]
            assert states['not_run']==[None,None,['3/8','1/2']]
        else:
            reports=[]
            for j,b in enumerate(['00001110','00001111'],1):
                args=['--a','11000000','--b',b]
                assert examples[j]=='python -B -X utf8 '+lab+'compare_weights.py '+' '.join(args)
                reports.append(json.loads(call('compare_weights',*args).stdout)['labels'])
            assert [(x['question'],x['parent']) for x in reports]==[('1/8','-1/12'),('1/4','0')]
            census=json.loads(call('compare_weights','--census').stdout)['census']
            cells=Counter()
            for bits in product((0,1),repeat=16):
                diff=[bits[8+j]-bits[j] for j in range(8)]
                u,v=sum(diff[:4]),sum(diff[4:])
                cells[u,v]+=1
            opposite=sum(n for (u,v),n in cells.items() if (u+v)*(2*u+v)<0)
            one_tie=sum(n for (u,v),n in cells.items() if (u+v==0)!=(2*u+v==0))
            assert census['all_tables']==sum(cells.values())==65536 and len(cells)==81
            assert census['opposite']==opposite==464 and census['one_tie']==one_tie
            scores=dict(states=states,cells=[[u,v,str(F(u+v,8)),str(F(2*u+v,12)),n] for (u,v),n in sorted(cells.items())])
        assert all(digest(work/k)==v for k,v in hashes.items())
    assert not work.exists()
extras=dict(pin=pin,archives=archives,assets={},scores=scores,commands=3,census=census,tests=8,model_runs=0,released=True)
save(SELF,dict(pages={PAGE:digest(ROOT/PAGE)},cases=cases,**extras))
