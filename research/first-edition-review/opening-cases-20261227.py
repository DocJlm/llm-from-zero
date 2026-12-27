"""Check the worked examples in four first-part lessons, against frozen local inputs."""
from fractions import Fraction
from math import log, isclose
from pathlib import Path
import json
import subprocess
import sys
import torch
from part17_reader_zip import digest,read,write,HERE,ROOT

SELF=Path(__file__).resolve()
PAGES={"103":"docs/zh-cn/course/01-understanding-models/from-base-to-assistant.md","104":"docs/zh-cn/course/01-understanding-models/prompt-retrieval-finetuning.md","106":"docs/zh-cn/course/01-understanding-models/model-size-and-openness.md","108":"docs/zh-cn/course/01-understanding-models/choose-learning-route.md"}
EXAMPLE=ROOT/'docs/.vitepress/theme/utils/handbook-context.mjs'
LAB=ROOT/'labs/01-one-parameter/train.py'
QWEN=ROOT/'labs/24-qwen3'
INDEX=HERE/'qwen-weights-20261227.json'


def answer():
    # Three causal rows, target IDs 1 (80) and 2 (%). No target on the first row.
    probs=torch.tensor([[.4,.3,.3],[.125,.75,.125],[.25,.25,.5]],dtype=torch.double)
    logits=probs.log().requires_grad_()
    labels=torch.tensor([-100,1,2])
    ce=torch.nn.functional.cross_entropy
    terms=ce(logits,labels,reduction='none')
    avg=ce(logits,labels)
    assert terms[0].item()==0 and isclose(avg.item(),-(log(.75)+log(.5))/2,abs_tol=1e-14)
    avg.backward()
    assert torch.equal(logits.grad[0],torch.zeros(3,dtype=torch.double))
    assert all(logits.grad[i,k]<0 for i,k in [(1,1),(2,2)])
    shifted=logits.detach().clone()
    shifted[0]=torch.tensor([8.,-4.,5.])
    assert ce(shifted,labels).item()==avg.item()
    assert ce(shifted,torch.tensor([0,1,2])).item()!=ce(logits.detach(),torch.tensor([0,1,2])).item()
    return dict(targets=labels.tolist(),chances=probs.tolist(),perRow=terms.tolist(),
                used=2,average=avg.item(),logitGradient=logits.grad.tolist())


def handbook():
    js="""import {assembleHandbook} from './docs/.vitepress/theme/utils/handbook-context.mjs'
const results=[]
for(const i of [0,1,2])for(const n of [50,56,70]) results.push(assembleHandbook(i,n))
console.log(JSON.stringify(results))"""
    rows=json.loads(subprocess.check_output(['node','--input-type=module','-e',js],cwd=ROOT))
    expected=[([24,14],38),([24,32],56),([24,32,14],70),([32,14],46),
              ([32,24],56),([32,24,14],70),([24,14],38),([24,14],38),([24,14],38)]
    assert len(rows)==9
    for rec,(kept,total) in zip(rows,expected,strict=True):
        assert [item['cost'] for item in rec['included']]==kept
        assert total==rec['used'] and total<=rec['limit']
        assert (32 in kept)==(rec['outcome']=='present')
        assert ('19:30' in ''.join(r['text'] for r in rec['included']))==(32 in kept)
    assert rows[0]['included']==rows[6]['included'] and rows[0]['outcome']!=rows[6]['outcome']
    return [dict(ids=[v['id'] for v in r['rows']],included=[v['id'] for v in r['included']],
                 budget=r['limit'],used=r['used'],status=r['outcome']) for r in rows]


def sizes():
    sys.path.insert(0,str(QWEN))
    import qwen3_evidence
    observed=qwen3_evidence.run()
    entries={r['source']['repository']:r for r in observed['models']}
    evidence=read(INDEX)
    assert evidence['program']==digest(INDEX.with_suffix('.py'))
    compact=[]
    for r in evidence['items']:
        line=entries[r['repository']]
        assert line['source']['commit']==r['commit']
        assert line['source']['sha256']==r['metadata']['config.json']['sha256']
        assert line['parameters']['total']==r['parameters']==r['payload']//2
        assert r['payload']+r['header']==r['all_shards']==sum(s['bytes'] for s in r['shards'])
        assert r['with_index']==r['all_shards']+r['metadata']['model.safetensors.index.json']['bytes']
        compact.append([r['parameters'],r['payload'],r['header'],len(r['shards'])])
    assert compact==[[8190735360,16381470720,46056,5],[30532122624,61064245248,2330400,16]]
    assert [round(x[1]/1e9,2) for x in compact]==[16.38,61.06]
    ratio=compact[1][1]/compact[0][1]
    assert round(ratio,2)==3.73
    assert [round(10**9*b/2**30,2) for b in (4,2,1,.5)]==[3.73,1.86,.93,.47]
    return dict(configs=len(entries),matched=compact,relative=ratio,script=digest(Path(qwen3_evidence.__file__)))


def steps():
    results={}
    for rate in ('0.1','0.2','0.5'):
        raw=subprocess.check_output([sys.executable,'-B','-I','-S','-X','utf8',LAB,'--json',
                                     '--steps','4','--input','3','--rate',rate],cwd=ROOT)
        report=json.loads(raw)
        assert len(report['history'])==5 and report['config']['learning_rate']==float(rate)
        for step,item in enumerate(report['history']):
            # Closed form from the two examples, independent of the update implementation.
            w=2*(1-(1-5*Fraction(rate))**step)
            assert item==dict(step=step,weight=float(w),loss=float(Fraction(5,2)*(w-2)**2),gradient=float(5*(w-2)))
        assert report['inference']['prediction']==3*w
        results[rate]=dict(trace=report['history'],last=report['inference'])
    assert [x['last']['prediction'] for x in results.values()]==[5.625,6,-24.375]
    return results


if __name__=='__main__':
    if not __debug__:raise RuntimeError('Run with assertions enabled')
    torch.set_num_threads(1)
    doc={n:dict(path=p,sha256=digest(ROOT/p)) for n,p in PAGES.items()}
    val=dict(program=digest(SELF),pages=doc,inputs={p.name:digest(p) for p in (EXAMPLE,LAB,INDEX)},
             python=sys.version.split()[0],torch=torch.__version__,node=subprocess.check_output(['node','-v']).decode().strip(),
             supervision=answer(),packing=handbook(),weights=sizes(),training=steps())
    out=SELF.with_suffix('.json')
    if not out.exists():write(out,val)
    assert read(out)==val
    print(val['supervision']['average'],len(val['packing']),val['weights']['relative'],
          [v['last']['prediction'] for v in val['training'].values()])
