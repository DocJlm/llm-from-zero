from importlib import import_module
from pathlib import Path
from fractions import Fraction as F
import json,re
from part11_proof import ROOT,HERE,sha,digest,read,save,run

SELF=Path(__file__).resolve()
PAGE='docs/zh-cn/course/15-applications/organizing-prompts.md'
if not __debug__:raise ValueError('Enable assertions')
page=(ROOT/PAGE).read_text('utf8')

from io import BytesIO
from zipfile import ZipFile
from tempfile import TemporaryDirectory
import sys,subprocess
PIN='b188025af478ba7c356998bcc3593b544b9c4dd8'
NAME='application-retrieval'
PATH=f'docs/public/labs/{NAME}/{NAME}.zip'
from part11_proof import git
raw=git(PIN,PATH)
archive=dict(path=PATH,sha256=sha(raw),bytes=len(raw))
assert archive['sha256']+'  '+PATH[12:] in git(PIN,'docs/public/labs/archive-checksums.txt').decode().splitlines()
with ZipFile(BytesIO(raw)) as z:
    names=z.namelist()
    assert len(raw)==6212021 and len(names)==len(set(names))==1238 and z.testzip() is None
    assert all(n.startswith(NAME+'/') and '..' not in n and re.fullmatch('[A-Za-z0-9_./-]+',n) and '//' not in n for n in names)
    files={n[len(NAME)+1:]:z.read(n) for n in names if n.startswith(NAME+'/labs/84-prompt-assembly/')}
sources={k:sha(b) for k,b in files.items()}
def checked(top,*args):
    p=subprocess.run([sys.executable,'-B','-X','utf8',*args],cwd=top,capture_output=True,encoding='utf8',timeout=120)
    if p.returncode:raise RuntimeError((p.stdout+p.stderr)[-1200:])
    return p.stdout,p.stderr
def write(top):
    for k,b in files.items():
        p=top/k
        assert p.resolve().is_relative_to(top)
        p.parent.mkdir(parents=True,exist_ok=True)
        with p.open('xb') as f:f.write(b)
import sys,tokenizers,jinja2
from jinja2.sandbox import ImmutableSandboxedEnvironment
from tokenizers import Tokenizer

manifest=HERE/'part13-conversion.json'
m=read(manifest)['source_manifest']
assert m['repo_id']=='Qwen/Qwen3-0.6B' and m['revision']=='c1899de289a04d12100db370d81485cdf75e47ca'
root=Path(sys.argv[1])
ids={}
for name in ['tokenizer.json','tokenizer_config.json']:
    record,=[f for f in m['files'] if f['file']==name]
    assert (root/name).stat().st_size==record['bytes'] and digest(root/name)==record['sha256']
    ids[name]=record['sha256']
assert tokenizers.__version__=='0.22.1' and jinja2.__version__=='3.1.6'
tok=Tokenizer.from_file(str(root/'tokenizer.json'))
assert tok.truncation is None and tok.padding is None
template=ImmutableSandboxedEnvironment(trim_blocks=True,lstrip_blocks=True).from_string(read(root/'tokenizer_config.json')['chat_template'])

history=[{'role':'user','content':'怎样记录实验？'},{'role':'assistant','content':'把初值、学习率、更新规则和数据来源分别记下。'}]
variants=list(map(json.loads,re.findall(r'\x60{3}json\n(.*?)\x60{3}',page,re.S)))
assert len(variants)==3
cases={}
for i,base in enumerate(variants):
    for extra in [0,1]:
        messages=base[:1]+history*extra+base[1:]
        for thinking in [False,True]:
            text=template.render(messages=messages,tools=None,add_generation_prompt=True,enable_thinking=thinking)
            hand=''.join('<|im_start|>'+r['role']+'\n'+r['content']+'<|im_end|>\n' for r in messages)
            assert text==hand+'<|im_start|>assistant\n'+('' if thinking else '<think>\n\n</think>\n\n')
            result=tok.encode(text,add_special_tokens=False)
            assert tok.decode(result.ids,skip_special_tokens=False)==text
            n=len(result.ids)
            start=text.index('## 当前材料')
            stop=text.index('## 当前问题')
            spans=[j for j,(left,right) in enumerate(result.offsets) if right>start and left<stop]
            content_tokens=sum(len(tok.encode(r['content'],add_special_tokens=False).ids) for r in messages)
            cases[f'{i}-{extra}-{int(thinking)}']=dict(n=n,bare=content_tokens,count=len(messages),
                card=[spans[0],spans[-1]+1],chars=len(text),utf8=len(text.encode()),input=sha(text.encode()),
                tokens=sha(json.dumps(result.ids,separators=(',',':')).encode()))

assert len(sources)==13
with TemporaryDirectory(prefix='assemble-') as temp:
    top=Path(temp).resolve()
    write(top)
    commands=re.findall(r'^\x60{3}powershell\n(.*?)\n\x60{3}',page,re.S|re.M)
    assert len(commands)==2
    first,second=commands
    assert first=='python -B -m unittest discover -s labs/84-prompt-assembly -p test_assembly.py'
    assert second=='python -B labs/84-prompt-assembly/assemble.py --out labs/runs/prompt-assembly/attempt-01'
    _,log=checked(top,*first.split()[2:])
    assert 'Ran 5 tests ' in log and log.strip().endswith('OK')
    checked(top,*second.split()[2:])
    old=top/'labs/84-prompt-assembly/results/reference-v1'
    new=top/second.split()[-1]
    current=read(new/'report.json')
    ref=read(old/'report.json')
    assert current.keys()==ref.keys() and all(v==ref[k] for k,v in current.items() if k!='created_utc')
    assert current['model_execution']==current['tokenizer_execution']=='not_performed'
    snapshots={}
    for item in current['source_files']:
        path=item['snapshot_file']
        assert (new/path).read_bytes()==(old/path).read_bytes()==files[item['repository_path']]
        snapshots[path]=digest(new/path)
        assert snapshots[path]==item['sha256']
    assert len(snapshots)==3
    for i,row in enumerate(current['variants']):
        f=new/row['messages_file']
        assert f.read_bytes()==(old/f.name).read_bytes()
        assert read(f)==variants[i] and digest(f)==row['messages_sha256']
        snapshots[f.name]=digest(f)
        assert row['example_ids']==['D1','D2'][:i] and row['example_count']==i and row['message_count']==2
        assert row['material_id']=='C01' and row['task_id']=='PROMPT-C01'
        user=variants[i][-1]['content']
        assert user.split('## 当前材料')[1]==variants[0][-1]['content'].split('## 当前材料')[1]
        assert (len(user),len(user.encode()),f.stat().st_size)==[(198,477,918),(397,931,1378),(604,1421,1873)][i]
assert not top.exists()
assert F(5)-F(1,4)*2*(5-3)==4 and 3-F(1,4)*2*(3-1)==2 and 0-F(1,2)*2*(0+1)==-1
assert 512-sum([100,120,160,24,64])==44 and 44-60==-16
assert all(h['content'] in page for h in history)
scores={}
for key,row in cases.items():
    v,h,t=map(int,key.split('-'))
    assert row['n']==[211,347,485][v]+30*h-4*t
    assert row['bare']==[194,330,468][v]+20*h
    a,b=row['card']
    assert b-a==50 and a==[83,219,357][v]+30*h
    full=template.render(messages=variants[v][:1]+history*h+variants[v][1:],tools=None,add_generation_prompt=True,enable_thinking=bool(t))
    segment=full[full.index('## 当前材料'):full.index('## 当前问题')]
    assert tok.decode(tok.encode(full,add_special_tokens=False).ids[a:b],skip_special_tokens=False)==segment
    for reserve in (24,64,128):
        scores[key+'-'+str(reserve)]=[max(0,512-row['n']),512-row['n']-reserve]
extras=dict(archive=archive,pin=PIN,sources=sources,tests=5,snapshots=snapshots,model=m['repo_id'],revision=m['revision'],
            manifest=digest(manifest),resources=ids,tokenizers=tokenizers.__version__,jinja2=jinja2.__version__,scores=scores,
            python=sys.version.split()[0])
save(SELF,dict(pages={PAGE:digest(ROOT/PAGE)},cases=cases,**extras))
