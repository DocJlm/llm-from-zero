"""Replay the fixed historical routing method with two toy inputs, never load a checkpoint."""
import ast
from hashlib import sha256,sha1
from math import log
from pathlib import Path
from types import SimpleNamespace
from urllib.request import urlopen
import torch
import torch.nn.functional as F
from part17_reader_zip import ROOT,HERE,read,digest,write

SELF=Path(__file__).resolve()
INPUT=HERE/'model-members-20261227.json'
REF='eb3d6c271eedd52a30e9d2125c959b97a36d9f72'
EXPECTED='1a5abf7a077947d368d193bc5219d3bab6b9ffe2041eec9679f446e03f344ed5'


def route():
    r,=[r for r in read(INPUT)['items'] if r['old']==REF]
    file,=[e for e in r['entries'] if e['path']=='mistral/moe.py']
    assert file['state']=='absent'
    src=ROOT/'.references/mistral-early-code-v1/mixtral-initial-support/mistral/moe.py'
    if src.is_file():
        raw=src.read_bytes()
    else:
        with urlopen('https://raw.githubusercontent.com/mistralai/mistral-inference/'+REF+'/mistral/moe.py',timeout=30) as s:
            raw=s.read(1110)
    assert sha256(raw).hexdigest()==EXPECTED and len(raw)==1109
    assert sha1(b'blob 1109\0'+raw).hexdigest()==file['old']
    layer,=[n for n in ast.parse(raw).body if isinstance(n,ast.ClassDef) and n.name=='MoeLayer']
    step,=[n for n in layer.body if isinstance(n,ast.FunctionDef) and n.name=='forward']
    # The selected method has no decorators and calls only torch, F and the supplied toy modules.
    assert not step.decorator_list
    env={'torch':torch,'F':F}
    exec(compile(ast.Module(body=[step],type_ignores=[]),'<checked method>','exec'),env)
    return env['forward'],[step.lineno,step.end_lineno]


def run(forward,tail):
    scores=torch.tensor([[log(3),0.0]+[log(tail)]*6,[0.0,log(3)]+[log(tail)]*6],dtype=torch.float32)
    x=torch.ones((2,1))
    sizes=[]
    def expert(value):
        def apply(rows):
            sizes.append(len(rows))
            return rows*value
        return apply
    layer=SimpleNamespace(args=SimpleNamespace(num_experts_per_tok=2),
                          gate=lambda rows:scores,experts=[expert(n) for n in [8,4,40,50,60,70,80,90]])
    y=forward(layer,x)
    picked,ids=scores.topk(2,dim=1)
    weights=picked.softmax(dim=1)
    values=torch.tensor([8.,4.,40.,50.,60.,70.,80.,90.])
    top_sum=(weights*values[ids]).sum(dim=1)
    incorrect=(scores.softmax(dim=1).gather(1,ids)*values[ids]).sum(dim=1)
    assert sizes==[2,2,0,0,0,0,0,0]
    assert torch.allclose(y[:,0],torch.tensor([7.,5.])) and torch.allclose(top_sum,y[:,0])
    assert torch.allclose(incorrect,torch.tensor([28.,20.])/(4+6*tail))
    return dict(tailExp=tail,selected=ids.tolist(),weights=weights.tolist(),rowsReceived=sizes,
                actual=y[:,0].tolist(),withoutRenormalization=incorrect.tolist())


def main():
    torch.set_num_threads(1)
    forward,lines=route()
    rows=[run(forward,t) for t in (0.5,0.25)]
    assert rows[0]['actual']==rows[1]['actual']
    record=dict(program=digest(SELF),input=digest(INPUT),version=torch.__version__,device='cpu',revision=REF,
                sourceSHA256=EXPECTED,lines=lines,trials=rows,checkpointLoaded=False,training=False)
    out=SELF.with_suffix('.json')
    if not out.exists():write(out,record)
    assert read(out)==record
    print(lines,rows)


if __name__=='__main__':
    if not __debug__:raise RuntimeError('Enable assertions')
    main()
