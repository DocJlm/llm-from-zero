"""Compare rendered prompts and SVG endpoints with the original inputs and downloaded logits."""
from hashlib import sha256
from importlib import import_module
from itertools import product
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from urllib.request import urlopen
from zipfile import ZipFile

from part17_reader_zip import HERE,ROOT,digest,read,write

NAME='mod7-pairing'
RAW=Path('labs/29-gpt-early')
PAGES=['labs/gpt-early','models/gpt-early','papers/gpt-3','course/15-applications/organizing-prompts']


def replay(saved,work):
    meta=read(HERE/(NAME+'-bundle.json'))
    assert digest(saved)==meta['sha256']==digest(ROOT/meta['archive'])
    with TemporaryDirectory(dir=work) as tmp, ZipFile(saved) as z:
        root=Path(tmp).resolve()
        assert z.testzip() is None and len(z.namelist())==len(meta['members'])==38
        for suffix,h in meta['members'].items():
            dest=root/suffix
            assert dest.resolve().is_relative_to(root)
            raw=z.read(NAME+'/'+suffix)
            assert sha256(raw).hexdigest()==h
            if suffix!='START.txt':
                assert raw==(ROOT/suffix).read_bytes()
            dest.parent.mkdir(parents=True,exist_ok=True)
            dest.write_bytes(raw)
        def run(*args,expect=0):
            p=subprocess.run([sys.executable,'-B','-S','-X','utf8',*args],cwd=root,capture_output=True,timeout=60)
            assert p.returncode==expect,p.stderr[-480:]
            return p
        d=RAW/'pairing'
        assert json.loads(run(d/'pairs.py').stdout)==read(root/d/'plan.json')
        log=run(d/'check.py').stdout
        assert log==run(d/'check.py').stdout and b'different pairs 360 both 6' in log
        assert b'Ran 5 tests' in run('-m','unittest','discover','-s',str(d)).stderr
        path=root/d/'observed.json'
        data=read(path)
        altered=read(path)
        altered['results'][2]['logits'][48][5]+=0.01
        write(path,altered)
        refused=run(d/'check.py',expect=1)
        assert b'AssertionError' in refused.stderr
        return dict(zip=digest(saved),members=len(meta['members']),tests=5,runs=2,stdout=sha256(log).hexdigest(),
                    python=sys.version.split()[0],damaged_copy_exit=refused.returncode),data


def oracle(row):
    pairs=list(zip(row[:-1:2],[v-7 for v in row[1:-1:2]]))
    counts=[42]
    possible=list(product(range(1,7),range(7)))
    for x,y in pairs:
        possible=[(a,b) for a,b in possible if (a*x+b)%7==y]
        counts.append(len(possible))
    return pairs,possible,counts


def validate(result,data):
    assert not result['errors'],result['errors']
    assert len(result['results'])==3
    old=read(ROOT/'docs/.vitepress/theme/data/mod7-test.json')
    assert [s['seed'] for s in data['results']]==old['seeds']
    views=[]
    for record in result['results']:
        assert [(r[0],r[1]) for r in record['rows']]==list(product(range(45),[0,1]))
        for i,order,wires,body,values,narration,prompt,guess,overflow in record['rows']:
            assert not overflow,(record['width'],i)
            j=4*i+2*order
            targets=[]
            for side in (0,1):
                row=data['ids'][j+side]
                pairs,options,_=oracle(row)
                (a,b),=options
                targets.append((a*row[-1]+b)%7)
                wire=wires[side]
                assert wire['text']=='，'.join(f'{x} → {y}' for x,y in pairs)
                assert wire['label']=='，'.join(f'{x} 对应 {y}' for x,y in pairs)
                digits=list(map(int,wire['digits']))
                assert digits==row[:4:2]+[v-7 for v in data['ids'][j][1:4:2]]
                assert wire['path']==['M0 25H100 M0 75H100','M0 25L100 75 M0 75L100 25'][side]
            assert list(map(int,values))==targets
            assert f'都问 {row[-1]}，' in prompt
            assert ('判断正确' in guess)==(targets[0]!=targets[1])
            different=both=0
            for actual,seed in zip(body,data['results'],strict=True):
                x,y=[s.index(max(s)) for s in seed['logits'][j:j+2]]
                label={(True,True):'两边都对',(True,False):'只对 A',(False,True):'只对 B',(False,False):'两边都错'}[(x==targets[0],y==targets[1])]
                assert actual==[str(seed['seed']),str(x),str(y),label],(i,actual)
                different+=x!=y
                both+=[x,y]==targets
            assert narration==f'五次配对中，{different} 次改选，{both} 次两边都对。'
        questions=record['original']
        assert len(questions)==(336 if record['width']==390 else 32)
        for n,k,m,shown,trail,explanation,gold,answers,summary,overflow in questions:
            assert overflow<=1
            q=old['questions'][n]
            case=q['cases'][['clean','reverse','rotate_y'][m]+str(k)]
            pairs,options,counts=oracle(case['ids'])
            assert shown==[f'{x} → {y}' for x,y in pairs]
            assert [int(t.replace('→','')) for t in trail]==counts
            assert int(gold)==q['answer'] and list(map(int,answers))==case['answers']
            assert f"五次中答对 {case['answers'].count(q['answer'])} 次" in summary
            if len(options)==1:
                (a,b),=options
                target=(a*q['q']+b)%7
                assert f"（{a} × {q['q']} + {b}）除以 7，余数为 {target}" in explanation
                if m==2:
                    assert f"按眼前的演示，答对 {case['answers'].count(target)} 次" in summary
            elif not options:
                assert f'第 {counts.index(0)} 条' in explanation and '按眼前的演示' not in summary
            else:
                valid=sorted({(a*q['q']+b)%7 for a,b in options})
                assert '、'.join(map(str,valid)) in explanation
        views.append(dict(width=record['width'],theme=record['theme'],arrival=record['arrival'],size=record['size'],
            paired_states=len(record['rows']),answer_cells=len(record['rows'])*10,original_states=len(questions),
            paired_sha256=sha256(json.dumps(record['rows'],ensure_ascii=False).encode()).hexdigest(),
            original_sha256=sha256(json.dumps(questions,ensure_ascii=False).encode()).hexdigest()))
    assert len({r['paired_sha256'] for r in views})==1
    return views


def visit(mode,cli,work,folder,port):
    assert mode in ['normal','pages']
    site=f'http://127.0.0.1:{port}/llm-from-zero/zh-cn/'
    inputs={}
    for slug in PAGES:
        page=folder/'zh-cn'/(slug+'.html')
        with urlopen(site+slug,timeout=45) as res:
            assert res.read()==page.read_bytes()
        inputs[slug]=digest(page)
    cfg=dict(site=site,mode=mode,work=work.as_posix())
    template=Path(__file__).with_suffix('.js')
    target=work/('reader-'+mode+'.js')
    target.write_text(template.read_text('utf8').replace('__CONFIG__',json.dumps(cfg)),encoding='utf8')
    result=import_module('kimi-sparse').exercise(cli,target)
    write(work/('reader-'+mode+'.json'),result)
    package,data=replay(work/(mode+'.zip'),work)
    views=validate(result,data)
    shots={f:digest(work/f) for r in result['results'] for f in r['screens']}
    out=dict(commit=read(HERE/(NAME+'-build.json'))['commit'],mode=mode,port=port,
             checker=digest(template),driver=digest(Path(__file__)),views=views,screens=shots,
             package=package,inputs=inputs,errors=result['errors'])
    write(HERE/f'{NAME}-reader-{mode}.json',out)
    print(mode,len(views),sum(r['answer_cells'] for r in views),package,flush=True)


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions')
    visit(sys.argv[1],sys.argv[2],Path(sys.argv[3]),Path(sys.argv[4]),int(sys.argv[5]))
