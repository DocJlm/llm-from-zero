import ast
from decimal import Decimal
from fractions import Fraction
from hashlib import sha256
from importlib.metadata import version
from itertools import product
import json
import os
from pathlib import Path
import re
import subprocess

from part17_reader_zip import ROOT,HERE,read,write,digest

SELF=Path(__file__).resolve()
PIN='286773a70258c58658fae631707833ed9761decb'
SEED=ROOT/'.references/seed-oss-primary-v1'
BOOKS={'thinking':'2504.13914v3.pdf','adaptive':'seed1.8-card.pdf'}
MSG='两个计数器从 2 和 4 开始，交换后第一个是多少？'


def hash_bytes(b):
    return sha256(b).hexdigest()


def evidence():
    import fitz
    records={}
    for slug,name in BOOKS.items():
        path=ROOT/'.references/seed-intake-v1/papers'/name
        h=digest(path)
        assert h=={'thinking':'fbb6de84cc6868b70235e58ab616e70a4add663b0487decaaf0822dc8a12e88f',
                   'adaptive':'79bcbf9cb4cf7aca4882cbb6d97f008dd8b15954ed985156b4ddec071c32e5c3'}[slug]
        with fitz.open(path) as pdf:
            page=pdf[6]
            plain=' '.join(page.get_text().split())
            record=dict(sha256=h,physicalPage=7,pages=len(pdf))
            if slug=='thinking':
                assert 'Dynamic Sampling' in plain and 'Token-level Loss' in plain
            else:
                words=page.get_text('words')
                prose=plain.split('Agentic Search. In real-world',1)[1]
                ranks={}
                for benchmark,term in [('BrowseComp-en','BrowseComp-en'),('BrowseComp-zh','BrowseComp-zh'),
                                       ('GAIA','GAIA'),('WideSearch','WideSearch'),('HLE','HLE')]:
                    label=next(w for w in words if w[4].startswith(term) and w[0]<240)
                    last=max((w for w in words if abs(w[1]-label[1])<2),key=lambda w:w[0])
                    assert last[0]>480 and re.fullmatch(r'\d+\.\d',last[4]),last
                    if term=='GAIA':
                        value=re.search(r'highest score \(([\d.]+)\) on GAIA',prose)[1]
                    else:value=re.search(r'(\d+\.\d) on '+term,prose)[1]
                    ranks[benchmark]=dict(table=last[4],prose=value,proseMinusTable=str(Decimal(value)-Decimal(last[4])))
                assert [x['proseMinusTable'] for x in ranks.values()]==['0.0','-2.8','5.8','0.0','0.0']
                record['claims']=ranks
                print('comparison',ranks,flush=True)
            records[slug]=record
    return records


def groups():
    records=[]
    for attempts in (2,4,8):
        for p in (Fraction(1,10),Fraction(1,2),Fraction(9,10)):
            mixed=Fraction()
            for xs in product((0,1),repeat=attempts):
                n=sum(xs)
                if 0<n<attempts:mixed+=p**n*(1-p)**(attempts-n)
            assert mixed==1-p**attempts-(1-p)**attempts
            records.append(dict(p=str(p),attempts=attempts,kept=str(mixed),callsPerRetained=str(attempts/mixed)))
    return records


def budgets():
    os.environ.update(HF_HUB_OFFLINE='1',TRANSFORMERS_OFFLINE='1',TOKENIZERS_PARALLELISM='false',
                      CUDA_VISIBLE_DEVICES='',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1')
    hf=SEED/'hf/Seed-OSS-36B-Instruct'
    gen=SEED/'repo/inference/generate.py'
    refs={x['path']:x for x in read(ROOT/'research/manifests/seed-oss-primary-v1.json')['sources']}
    used={}
    for path in [gen,*[hf/n for n in ('chat_template.jinja','tokenizer_config.json','tokenizer.json','config.json','special_tokens_map.json')]]:
        key=path.relative_to(ROOT).as_posix()
        assert digest(path)==refs[key]['sha256']
        used[path.name]=digest(path)
    script=ast.parse(gen.read_text('utf8'))
    keys={n.func.attr:[kw.arg for kw in n.keywords] for n in ast.walk(script) if isinstance(n,ast.Call)
          and isinstance(n.func,ast.Attribute) and n.func.attr in ('generate','apply_chat_template')}
    assert 'thinking_budget' in keys['apply_chat_template'] and 'thinking_budget' not in keys['generate']
    assert 'max_new_tokens' in keys['generate']
    from transformers import AutoTokenizer
    tok=AutoTokenizer.from_pretrained(hf,local_files_only=True,trust_remote_code=False)
    assert tok.chat_template==(hf/'chat_template.jinja').read_text('utf8')
    messages=[dict(role='user',content=MSG)]
    counts=[]
    for budget in (None,-1,0,1,511,512,513,1024,1025,2048,2049,4096,4097,8192,8193,16384,16385):
        kwargs={} if budget is None else dict(thinking_budget=budget)
        text=tok.apply_chat_template(messages,tokenize=False,add_generation_prompt=True,**kwargs)
        ids=tok.apply_chat_template(messages,tokenize=True,add_generation_prompt=True,**kwargs)
        assert ids==tok.encode(text,add_special_tokens=False)
        gear=re.search(r'every (\d+) tokens',text)
        step=int(gear[1]) if gear else None
        if budget is not None and budget>0:
            assert 'within '+str(budget)+' tokens' in text
            assert step==(128 if budget<=512 else 256 if budget<=1024 else 512 if budget<=4096 else 1024)
        else:assert not gear
        assert ('</seed:think>' in text)==(budget==0)
        counts.append(dict(budget=budget,interval=step,promptIds=len(ids),characters=len(text),
                           hash=hash_bytes(json.dumps(ids,separators=(',',':')).encode()),closed=budget==0))
    assert counts[0]['hash']==counts[1]['hash'] and counts[5]['hash']!=counts[6]['hash']
    print([(x['budget'],x['interval'],x['promptIds']) for x in counts],flush=True)
    return dict(files=used,keys=keys,message=MSG,promptCases=counts)


if __name__=='__main__':
    if not __debug__:raise ValueError('enable assertions')
    sources={}
    for slug in ['seed-oss','seed-thinking','seed-adaptive']:
        name='docs/zh-cn/papers/'+slug+'.md'
        sources[name]=hash_bytes(subprocess.check_output(['git','--no-replace-objects','show',PIN+':'+name],cwd=ROOT))
    result=dict(author=PIN,program=digest(SELF),pages=sources,pdfs=evidence(),mixed=groups(),tokenizer=budgets(),
                versions={k:version(k) for k in ('transformers','tokenizers','Jinja2','PyMuPDF')})
    out=SELF.with_suffix('.json')
    if out.exists():assert read(out)==result
    else:write(out,result)
