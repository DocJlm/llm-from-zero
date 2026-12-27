"""Recompute selected claims in the 17 disclosures. No model download or training."""
import ast
from fractions import Fraction
from hashlib import sha1,sha256
from importlib import import_module
import json
import math
from pathlib import Path
import re
import sys
import unicodedata

import torch
from part17_reader_zip import ROOT,HERE,read,digest,write

SELF=Path(__file__).resolve()
LESSONS=import_module('catalog-edition-20261227-practice')
MANIFEST=ROOT/'research/manifests'
SOURCES=ROOT/'.references'
FLOW=ROOT/'research/reading'


def worked_files():
    inventory=read(MANIFEST/'datawhale-scope-20261227.json')
    systems=read(MANIFEST/'diy-systems-20261226.json')
    vocab=read(MANIFEST/'diy-prefix-pairs-20261226.json')
    name=systems['repository']
    assert name==vocab['repository']=='datawhalechina/diy-llm'
    assert inventory['repositories'][name]['commit']==systems['pin']==vocab['pin']
    found={p:notes for r,p,notes in inventory['partialOnly'] if r==name}
    key1='coursework/assignment2-systems/requirements.txt'
    key2='coursework/assignment3-scaling/tokenizer.json'
    assert set(found)=={key1,key2}
    bindings={}
    for path,refs in found.items():
        body=(SOURCES/name/path).read_bytes()
        for src,line in refs:
            row=json.loads((FLOW/src).read_text('utf-8-sig').splitlines()[line-1])
            assert row['repository']==name and row['commit']==systems['pin']
            assert row['path']==path and row['status']=='partial'
            if 'blob_sha' in row:
                assert row['blob_sha']==sha1(b'blob '+str(len(body)).encode()+b'\0'+body).hexdigest()
        bindings[path]=dict(notes=refs,sha256=sha256(body).hexdigest(),bytes=len(body))
    roll=[r['exported'] for r in systems['revisions'] if 'exported' in r]
    assert roll[0]['sha256']==bindings[key1]['sha256']==systems['revisions'][-1]['files']['requirements.txt']['sha256']
    assert bindings[key2]['sha256']==vocab['pins'][key2.removeprefix('coursework/')]
    assert [v['pins'] for v in roll]==[82,84,87]
    assert [set(v['added_pins']) for v in roll]==[set(),{'pillow','torchvision'},{'iniconfig','pluggy','pytest'}]
    assert [b['pins']-a['pins'] for a,b in zip(roll,roll[1:])]==[2,3]
    assert roll[0]['hashes']==551 and roll[0]['lines']==759
    model=read(SOURCES/name/key2)['model']
    tokens=model['vocab']
    assert sorted(tokens.values())==list(range(50257))
    for i,(a,b) in enumerate(model['merges'],183):
        assert max(tokens[a],tokens[b])<tokens[a+b]==i
    assert len(model['merges'])==50074
    return dict(files=bindings,versions=[v['pins'] for v in roll],
                hashes=[v['hashes'] for v in roll],vocabulary=len(tokens),rules=len(model['merges']))


def boundaries():
    observed=[]
    suites=read(HERE/'part05-graphemes.json')['suites']
    for example in suites:
        v=example['version']
        file=SOURCES/'unicode-15.0-text'/(('' if v=='15.0.0' else v+'-')+'GraphemeBreakTest.txt')
        assert digest(file)==example['sha']
        row,=[(i,l.partition('#')[0].split()) for i,l in enumerate(file.read_text('utf8').splitlines(),1)
              if l.partition('#')[0].split()[1::2]==['2701','200D','2701']]
        chars=''.join(chr(int(code,16)) for code in row[1][1::2])
        assert len(chars)==3 and len(chars.encode())==9
        observed.append(dict(version=v,line=row[0],clusters=row[1].count('÷')-1,source=example['sha']))
    assert [(r['version'],r['clusters']) for r in observed]==[('15.0.0',1),('17.0.0',2)]
    return observed


def gradients():
    # Same float64 input, same slope. Compare the two AD directions separately.
    out={}
    for name,context in [('grad',torch.enable_grad),('no_grad',torch.no_grad),('inference',torch.inference_mode)]:
        x=torch.tensor(3.,dtype=torch.float64,requires_grad=True)
        with torch.autograd.forward_ad.dual_level():
            dual=torch.autograd.forward_ad.make_dual(x,torch.ones_like(x))
            with context():
                square=dual*dual
                factory=torch.ones(1,requires_grad=True)
                result=x*x
            _,tangent=torch.autograd.forward_ad.unpack_dual(square)
            slope=None if tangent is None else tangent.item()
        assert result.item()==9
        saved=torch.is_inference(result)
        try:
            derivative=torch.autograd.grad(result*x,x)[0].item()
        except RuntimeError as err:
            assert saved and 'Inference tensors cannot be saved for backward' in str(err)
            derivative=None
        cloned=torch.autograd.grad(result.detach().clone()*x,x)[0].item()
        out[name]=dict(records=result.requires_grad,forward=slope,isInference=saved,
                       factoryGrad=factory.requires_grad,multiplyGradient=derivative,copyGradient=cloned)
    assert [r['records'] for r in out.values()]==[True,False,False]
    assert [r['isInference'] for r in out.values()]==[False,False,True]
    assert [r['forward'] for r in out.values()]==[6,6,None]
    assert [r['multiplyGradient'] for r in out.values()]==[27,9,None]
    assert all(r['factoryGrad'] and r['copyGradient']==9 for r in out.values())
    return out


def solve():
    torch.set_num_threads(1)
    catalog=ROOT/'docs/.vitepress/theme/data/catalog.json'
    selected=LESSONS.probes(read(catalog))
    text={}
    checks=[]
    for i,(slug,title,keep) in enumerate(selected,1):
        path=ROOT/'docs/zh-cn'/(slug+'.md')
        body=path.read_text('utf8')
        answer=next(m[2].strip() for m in re.finditer(r'<summary[^>]*>(.*?)</summary>\s*(.*?)</details>',body,re.S) if m[1]==title)
        assert keep in answer
        text[i]=body
        checks.append(dict(slug=slug,page=digest(path),heading=title,answer=sha256(answer.encode()).hexdigest()))
    assert '| 5 | 数学 |' in text[1] and unicodedata.normalize('NFC','e\u0301')=='é'
    pair=worked_files()
    rows=ast.literal_eval(re.search(r'rows = (\[\n.*?\n\])',text[3],re.S)[1])
    assert rows[2][0]==5 and len(rows)==3
    for z in range(-10,11):
        assert (1/(1+math.exp(-z))>=.5)==(z>=0)
    # The two positive corners of XOR sum to the same score as the two negative ones.
    assert all((w+b)+(v+b)==b+(w+v+b) for w in range(-3,4) for v in range(-3,4) for b in range(-3,4))
    cuts=boundaries()
    table={'C':[.2,.3,.5]}
    assert table['A C'[-1]]==table['B C'[-1]]
    doc=['BOS',*'甲乙丙丁戊','EOS']
    batches=[[doc[k:k+3],doc[k+1:k+4]] for k in range(0,len(doc)-1,3)]
    assert batches[1][0]==list('丙丁戊') and [v for _,batch in batches for v in batch]==doc[1:]
    provenance=[('r01',b'same'),('r02',b'same')]
    assert len({key for key,_ in provenance})==2 and len({sha256(b).digest() for _,b in provenance})==1
    first=read(FLOW/'diy-llm-scaling-counts-20261210.json')['counts'][0]
    parts=first['parts']
    assert parts['token_embeddings']==parts['lm_head']==pair['vocabulary']*first['d_model']==19298688
    assert sum(parts.values())==first['all_parameters']==81178752
    assert parts['layers']+parts['ln_final']+parts['lm_head']==first['reported_non_embedding']==61830912
    assert 'C、D 都不训练任何模型' in text[10]
    expected=lambda p:3*p+(1-p)
    assert expected(Fraction(1,4))==Fraction(3,2) and expected(Fraction(1,2))==2
    assert 2*(5-1)==8 and 2*2*8==32
    grad=gradients()
    assert Fraction(3)-Fraction(1,10)*6==Fraction(12,5)
    attempts=re.findall(r'(?m)^\| [^|\n]+ \| (?:\x60)(learn-demo-\d+)\x60 \| (\d+) \| \x60([^|]+)\x60 \| \x60(rq-demo-\d+)\x60 \|',text[15])
    assert len(attempts)==3 and attempts[0][:2]==attempts[1][:2]!=attempts[2][:2]
    assert len({r[2] for r in attempts})==len({r[3] for r in attempts})==3
    pixels=torch.tensor([[10*i,5*i,255-10*i] for i in range(1,13)],dtype=torch.uint8).reshape(3,4,3)
    chw=pixels.permute(2,0,1).float().contiguous()
    assert pixels[1,3].tolist()==[80,40,175] and chw[2,1,3].item()==175
    assert list(chw.shape)==[3,3,4] and chw.element_size()*chw.numel()==144
    counter=[[[6,7],[7,8]],[[6,5],[9,8]]]
    effects=[[b-a for a,b in matrix] for matrix in counter]
    assert all(m[0][0]==6 and m[1][1]==8 for m in counter)
    assert effects==[[1,1],[-1,-1]]
    return dict(program=digest(SELF),probes=digest(LESSONS.SELF),torch=torch.__version__,python=sys.version.split()[0],
                catalog=digest(catalog),selections=checks,inputs=pair,unicode=cuts,batches=batches,
                inference=grad,attempts=[list(r) for r in attempts],pixel=pixels[1,3].tolist(),counterexamples=counter,
                differences=effects,modelsRun=False)


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions')
    output=SELF.with_suffix('.json')
    result=solve()
    if not output.exists():
        write(output,result)
    assert read(output)==result
    print(len(result['selections']),result['inference'])
