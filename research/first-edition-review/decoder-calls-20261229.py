"""Exercise the two lesson snippets and inspect the unchanged CPU Lab28 forward path."""
from fractions import Fraction
from hashlib import sha256
from importlib.util import spec_from_file_location,module_from_spec
from pathlib import Path
import json
import math
import re
import statistics
import subprocess
import sys
import torch

SELF=Path(__file__).resolve()
ROOT=SELF.parents[2]
PAGES=ROOT/'docs/zh-cn/course/06-transformer'
A=PAGES/'residual-normalization-ffn.md'
B=PAGES/'decoder-block.md'
LAB=ROOT/'labs/28-transformer-block/decoder.py'
OUT=SELF.with_suffix('.json')
SNIPPETS=['4e4a61bd8ccdbbfe21f7aa19475fec243c3e4ee7b9d96113c29d4cd2b5498384',
          '7fdb2e8c8f14aaacc74a544dbd3936d69ee6a52b5f470fdddac18d559b71814c',
          'aacd0fc91044cdc65932795aaa0be4a2c3bb02ead4650741426986a293aa8abd']


def sha(raw):
    return sha256(raw).hexdigest()


def lesson():
    def blocks(p):
        return re.findall(r'```python\n(.*?)```',p.read_text('utf8'),re.S)
    snippets=blocks(A)+[blocks(B)[-1]]
    assert [sha(s.encode()) for s in snippets]==SNIPPETS
    def run(body):
        return subprocess.check_output([sys.executable,'-I','-B','-X','utf8','-c',body],cwd=ROOT).decode().splitlines()
    ln=run('\n'.join(snippets[:2]))
    assert ln[1:]==['0.999985','1.499978']
    y=json.loads(ln[0])
    assert math.isclose(statistics.pvariance(y), (2/3)/(2/3+1e-5))
    assert math.isclose(statistics.variance(y),statistics.pvariance(y)*1.5)
    dropout=run(snippets[2])
    assert len(dropout)==3 and dropout[-1]=='86.0'
    for text,max_change,target in zip(dropout[:2],[90,100],[10000,19000],strict=True):
        count,average=text.split()
        count=int(count)
        assert abs(count-target)<1000 and math.isclose(float(average),5+max_change*(100000-count)/100000)
    return dict(snippets=SNIPPETS,layerNorm=ln,training=dropout[:2],evaluation=dropout[2])


def path():
    spec=spec_from_file_location('decoder',LAB)
    lab=module_from_spec(spec)
    sys.modules[spec.name]=lab
    spec.loader.exec_module(lab)
    lab.configure_cpu()
    model=lab.TinyDecoder()
    ids,labels=lab.make_batch()
    hooks=[]
    events=[]
    def watch(name):
        def hook(module,args,value):
            events.append([name,list(value.shape)])
        return hook
    for name,module in model.named_modules():
        assert not isinstance(module,torch.nn.Dropout)
        if isinstance(module,(lab.DecoderBlock,lab.FeedForward,torch.nn.LayerNorm,torch.nn.Embedding)) or name=='head':
            hooks.append(module.register_forward_hook(watch(name)))
    try:
        model.train()
        train=model(ids)
    finally:
        for hook in hooks:
            hook.remove()
    assert train.shape==(2,4,7) and labels.shape==(2,4)
    assert events==[[k,[2,4,8] if k!='position_embedding' else [4,8]] for k in
          ['token_embedding','position_embedding','blocks.0.norm1','blocks.0.norm2','blocks.0.ffn','blocks.0',
           'blocks.1.norm1','blocks.1.norm2','blocks.1.ffn','blocks.1','final_norm']]+[['head',[2,4,7]]]
    assert torch.equal(train,model.eval()(ids))
    ones=torch.full((2,3),2.,dtype=torch.float64)
    assert torch.count_nonzero(torch.nn.LayerNorm(3).double()(ones)).item()==0
    return events


def exact():
    cases={}
    for mode in ['once','twice','same_mask']:
        counts={}
        for a in range(10):
            for b in range(10):
                x=Fraction(81)
                for flag in {'once':[a],'twice':[a,b],'same_mask':[a,a]}[mode]:
                    x=x*Fraction(10,9) if flag else 0
                assert (5+x).denominator==1
                key=str(int(5+x))
                counts[key]=counts.get(key,0)+1
        mean=sum(int(k)*v for k,v in counts.items())/100
        cases[mode]=dict(counts=counts,mean=mean)
    assert cases['once']['counts']=={'5':10,'95':90}
    assert cases['twice']['counts']=={'5':19,'105':81}
    assert [r['mean'] for r in cases.values()]==[86,86,95]
    return cases


if __name__=='__main__':
    if not __debug__:
        raise ValueError('Enable assertions')
    checked=dict(driver=sha(SELF.read_bytes()),torch=str(torch.__version__),cpu=True,lesson=lesson(),
                 inputs={p.relative_to(ROOT).as_posix():sha(p.read_bytes()) for p in (LAB,A,B)},
                 lab28=path(),exact=exact(),trainingRun=False)
    if sys.argv[1:]==['--record']:
        assert not OUT.exists()
        OUT.write_bytes((json.dumps(checked,indent=2,ensure_ascii=False)+'\n').encode())
    assert json.loads(OUT.read_bytes())==checked
    print(checked['torch'],checked['lesson'],checked['exact'])
