"""Run the authored seven-token experiment and a separate CPU tensor comparison."""
from argparse import ArgumentParser
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
from io import BytesIO
from pathlib import Path
import json
import math
import struct
import subprocess
import sys
from zipfile import ZipFile

SELF=Path(__file__).resolve()
ROOT=SELF.parents[2]
LAB=ROOT/'labs/23-language-generation/language_generation.py'
ARCHIVE='docs/public/labs/text-language/text-language.zip'
OUT=SELF.with_suffix('.json')
D=1/1024
IDS=(1,6)
def digest(data):
    return sha256(data).hexdigest()


def load_lab():
    path=ROOT/ARCHIVE
    raw=path.read_bytes() if path.exists() else subprocess.check_output(['git','show','HEAD:'+ARCHIVE],cwd=ROOT)
    with ZipFile(BytesIO(raw)) as z:
        assert z.read('text-language/'+LAB.relative_to(ROOT).as_posix())==LAB.read_bytes()
    spec=spec_from_file_location('lab23',LAB)
    lab=module_from_spec(spec)
    spec.loader.exec_module(lab)
    assert lab.EOS==6 and lab.TOKENS[1]=='学'
    return lab,digest(raw)


def scores(higher,gap):
    row=[-math.inf]*7
    for i in IDS:
        row[i]=gap if i==higher else 0.0
    return row


def active(values):
    return [i for i,p in enumerate(values) if p>0]


def replay(lab):
    default=lab.generate(greedy=True)
    assert default['generated_ids']==[1,3,4,6]
    # Change only the first row, explicitly. Then feed each selected ID back to Lab23.
    start=lab.model_logits
    tiny=scores(6,2**-56)
    prob=lab.softmax(tiny)
    assert prob[1]==prob[6]==.5
    assert active(lab.top_k_filter(prob,1))==[1,6]
    def first(prefix):
        return tiny if prefix==[lab.BOS,'我'] else start(prefix)
    try:
        lab.model_logits=first
        direct=lab.generate(greedy=True)
    finally:
        lab.model_logits=start
    assert direct['generated_ids']==[6] and direct['stop_reason']=='eos'
    assert direct['trace'][0]['probabilities']['raw']==prob and direct['trace'][0]['uniform_draw'] is None
    assert lab.generate(greedy=True)==default
    assert lab.generate(prompt=('我','学'),greedy=True)['generated_ids']==[3,4,6]
    return dict(default=default['generated_ids'],gap=2**-56,afterSoftmax=[prob[i] for i in IDS],
                greedy=direct['generated_ids'],kept=active(lab.decode_distribution(tiny,top_k=1)['final']))


def cast(p,bits):
    code={16:'<e',32:'<f'}[bits]
    return struct.unpack(code,struct.pack(code,p))[0]


def examples(lab):
    for higher in (6,1,None):
        for temperature in (1,4):
            logits=scores(higher,D/temperature)
            ref=lab.softmax(logits)
            direct=max(range(7),key=logits.__getitem__)
            for bits in (16,32):
                rounded=[cast(x,bits) for x in ref]
                after=max(range(7),key=rounded.__getitem__)
                candidates=active(lab.top_k_filter(rounded,1))
                yield dict(higher=higher,temperature=temperature,bits=bits,scores=[logits[i] for i in IDS],
                           reference=[ref[i] for i in IDS],saved=[rounded[i] for i in IDS],
                           scoreID=direct,savedID=after,kept=candidates)


def torch_cpu(rows):
    import torch
    torch.set_num_threads(1)
    for row in rows:
        dtype={16:torch.float16,32:torch.float32}[row['bits']]
        x=torch.tensor([scores(row['higher'],D)],dtype=dtype,device='cpu')/row['temperature']
        assert x[0,list(IDS)].tolist()==row['scores']
        p=torch.softmax(x,dim=-1)
        assert p[0,list(IDS)].tolist()==row['saved']
        assert x.argmax(dim=-1).item()==row['scoreID'] and p.argmax(dim=-1).item()==row['savedID']
        assert torch.where(p[0]>=p.topk(1).values[0,0])[0].tolist()==row['kept']
        assert torch.where(x[0]>=x.topk(1).values[0,0])[0].tolist()==([row['higher']] if row['higher'] else list(IDS))
        promoted=torch.softmax(x,dim=-1,dtype=torch.float32)
        assert promoted.argmax(dim=-1).item()==row['scoreID']
    x=torch.tensor([1,1+2**-12],dtype=torch.float32,device='cpu')
    lost=x.half()
    assert x.argmax().item()==1 and lost.tolist()==[1,1] and lost.float().argmax().item()==0
    p=torch.softmax(lost,dim=0,dtype=torch.float32)
    assert p.tolist()==[.5,.5]
    return dict(version=str(torch.__version__),where='cpu',threads=1,cases=len(rows),promotedAgreements=len(rows),
                original=x.tolist(),stored=lost.tolist(),afterPromotion=p.tolist())


def main():
    cli=ArgumentParser()
    cli.add_argument('--record',action='store_true')
    cli.add_argument('--torch',action='store_true')
    args=cli.parse_args()
    lab,package=load_lab()
    rows=list(examples(lab))
    assert len(rows)==12
    miss=[r for r in rows if r['scoreID']!=r['savedID']]
    assert len(miss)==1 and (miss[0]['higher'],miss[0]['temperature'],miss[0]['bits'])==(6,4,16)
    assert sum(len(r['kept'])==2 for r in rows)==6
    result=dict(program=digest(SELF.read_bytes()),lab=digest(LAB.read_bytes()),zip=package,
                demo=replay(lab),rows=rows,inference=False)
    if args.torch:
        result['torch']=torch_cpu(rows)
    if args.record:
        assert args.torch and not OUT.exists()
        OUT.write_bytes((json.dumps(result,indent=2,ensure_ascii=False)+'\n').encode())
    old=json.loads(OUT.read_bytes())
    if not args.torch:
        old.pop('torch')
    assert result==old
    print('Lab23',result['demo'],'settings',len(rows),'different',len(miss),'torch',result.get('torch'))


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions')
    main()
