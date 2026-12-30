"""One build for all 10 lessons. Read ZIPs from Git, never stage local ZIP copies."""
from collections import Counter
from importlib import import_module
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import json,re,subprocess,sys
import part10_preview as site
from part11_proof import HERE,ROOT,read,digest,sha,git

SELF=Path(__file__).resolve()
PIN='aa5314b0617d5e0a3d73ec1466eb0391a6a09505'
if not __debug__:raise ValueError('Enable assertions')
catalog='docs/.vitepress/theme/data/catalog.json'
current=read(ROOT/catalog)
inputs={}
tests=set()
pages=[]
assets={}
archives={}
count=Counter()

def remember(rel):
    if rel not in inputs:inputs[rel]=digest(ROOT/rel)
    return inputs[rel]
def add_asset(k,v):
    assert re.fullmatch('docs/public/(?:labs|images)/[-a-zA-Z0-9._/]+',k) and '..' not in k and '//' not in k
    assert assets.setdefault(k,v)==v
for i in range(10):
    n=i+1701
    stem='part17'+chr(97+i)+'-goals-20261230'
    audit=import_module(stem+'-check')
    tests.update(audit.TESTS)
    lab=read(HERE/(stem+'-labs.json'))
    history=read(HERE/(stem+'-site.json'))
    assert not history['errors'] and history['released'] and not history['uploaded'] and history['fixtureOnly']
    assert len(history['visits'])==4 and all(v[2:]==[n,0] for v in history['visits'])
    article,=[r for r in current if r['kind']=='course' and r['order']==n]
    slug='zh-cn/'+article['slug']
    page='docs/'+slug+'.md'
    assert lab['pages']=={page:remember(page)}
    ledger=(HERE/(stem+'.md')).read_text('utf8')
    urls=[line.split(' | ')[1] for line in ledger.splitlines() if line.startswith('| [')]
    assert article['goals']==urls and audit.REV in ledger
    for k,v in history['inputs'].items():
        assert remember(k)==v,(n,k)
    for suf in ['-labs.py','-labs.json','-site.py','-site.js','-site.json','-check.py','.md']:
        remember((HERE/(stem+suf)).relative_to(ROOT).as_posix())
    program=(HERE/(stem+'-site.py')).read_text('utf8')
    widget,=re.findall(str(n)+r":\s*'([^']+)'",program)
    for k,v in lab.get('assets',{}).items():add_asset(k,v)
    names=set()
    for item in lab.get('archives',[lab.get('archive'),lab.get('extra')]):
        if not item:continue
        k=item['path']
        names.add(k)
        assert archives.setdefault(k,(item['bytes'],item['sha256']))==(item['bytes'],item['sha256'])
    text=(ROOT/page).read_text('utf8')
    links=re.findall(r'\]\((/labs/[-a-zA-Z0-9._/]+\.zip)\)',text)
    assert set('docs/public'+l for l in links)==names,(n,links,names)
    for width in (320,1280):
        assert sorted((k,num,d) for w,num_id,k,num,d in history['links'] if w==width and num_id==n)==sorted((v[1:],*archives['docs/public'+v]) for v in links)
    count.update(goals=len(urls),views=len(history['visits']),states=len(history['states']),downloads=len(history['links']))
    pages.append([n,slug,widget,len(links)])
assert count==dict(goals=54,views=40,states=9328,downloads=38)
assert len(archives)==19 and not assets
for k in tests:remember(k)
def batch(keys):
    keys=sorted(keys)
    for i in range(0,len(keys),100):
        group=keys[i:i+100]
        from io import BytesIO
        buf=BytesIO(subprocess.check_output(['git','cat-file','--batch'],input=''.join(PIN+':'+k+'\n' for k in group).encode(),cwd=ROOT))
        for k in group:
            _,kind,size=buf.readline().split()
            b=buf.read(int(size))
            assert kind==b'blob' and len(b)==int(size) and buf.read(1)==b'\n'
            yield k,b
        assert not buf.read()
for k,raw in batch(inputs):assert sha(raw)==inputs[k],k
print('verified',len(inputs),count,len(tests),flush=True)
with subprocess.Popen(['git','cat-file','--batch'],cwd=ROOT,stdin=subprocess.PIPE,stdout=subprocess.PIPE) as stream:
    for k,(n,v) in sorted(archives.items()):
        stream.stdin.write((PIN+':'+k+'\n').encode())
        stream.stdin.flush()
        _,kind,size=stream.stdout.readline().split()
        assert kind==b'blob' and int(size)==n
        assert sha(stream.stdout.read(n))==v and stream.stdout.read(1)==b'\n'
    stream.stdin.close()
    assert stream.wait(timeout=20)==0
print('verified',len(archives),'archives',flush=True)
links=SELF.with_name(SELF.stem+'-links.mjs')
browser=SELF.with_name(SELF.stem+'-site.js')
render=json.loads(subprocess.check_output(['node',str(links)],cwd=ROOT))
assert render==dict(pages=10,links=44,frags=26,zip=19,png=0,other=0,images=0,rendered=22,missing=[])
if '--node' in sys.argv:
    proc=subprocess.run(['node','--test','--test-concurrency=2','--test-reporter=tap',*sorted(tests)],capture_output=True,cwd=ROOT,timeout=370)
    log=proc.stdout.decode('utf8','replace')
    if proc.returncode:raise RuntimeError([l for l in log.splitlines() if 'not ok' in l or 'error:' in l][:8])
    print(log[-131:],flush=True)
    passed=int(re.search(r'# pass (\d+)',log)[1])
else:passed=None
if '--check' in sys.argv:
    previous=read(SELF.with_suffix('.json'))
    assert previous['driver']==digest(SELF) and previous['browser']==digest(browser) and previous['links']==digest(links)
    assert previous['render']==render and previous['history']==count and previous['released'] and previous['pin']==PIN
    assert len(previous['visits'])==20 and not previous['errors'] and all(row[6]==0 for row in previous['visits'])
    assert previous['input_count']==len(inputs) and (passed is None or previous['passed']==passed)
    print('stored build verified')
    sys.exit()
with TemporaryDirectory(prefix='study10-',dir=ROOT) as dirname:
    work=Path(dirname).resolve()
    (work/'.vitepress/theme').mkdir(parents=True)
    (work/'.vitepress/theme/index.js').write_text(site.ENTRY,'utf8')
    (work/'.vitepress/config.mjs').write_text(site.CONFIG.replace('第十编','第十七编'),'utf8')
    for n,slug,widget,total in pages:
        p=work/(slug+'.md')
        p.parent.mkdir(parents=True,exist_ok=True)
        md=(ROOT/'docs'/(slug+'.md')).read_text('utf8')
        p.write_text(md.replace('../.vitepress/theme/','../../docs/.vitepress/theme/'),'utf8')
    folder=work/'public'
    for k,b in batch(assets):
        assert sha(b)==assets[k]
        dest=folder/k.removeprefix('docs/public/')
        assert dest.resolve().is_relative_to(folder) and not dest.exists()
        dest.parent.mkdir(exist_ok=True,parents=True)
        dest.write_bytes(b)
    result=subprocess.run(['node','node_modules/vitepress/bin/vitepress.js','build',work.name],cwd=ROOT,capture_output=True,timeout=420)
    if result.returncode:raise RuntimeError((result.stdout+result.stderr).decode('utf8','replace')[:1247])
    folder=work/'.vitepress/dist'
    (folder/'favicon.svg').write_bytes((ROOT/'docs/public/favicon.svg').read_bytes())
    assert all(digest(folder/k.removeprefix("docs/public/"))==v for k,v in assets.items())
    assert not list(folder.rglob('*.zip'))
    for n,slug,widget,total in pages:
        html=(folder/(slug+'.html')).read_text('utf8')
        assert 'katex-error' not in html and 'class="'+widget+'"' in html,(n,widget)
    print('built',len(pages),len(assets),flush=True)
    with patch.object(site.http,'PORT',site.http.PORT+17),site.http.serve(work,folder):
        cfg=dict(base=f'http://127.0.0.1:{site.http.PORT}/llm-from-zero/',pages=pages)
        js=work/'exercise.js'
        js.write_text(browser.read_text('utf8').replace('__CONFIG__',json.dumps(cfg,ensure_ascii=False)),'utf8')
        report=site.http.cli_run.exercise(str(Path(sys.argv[1]).resolve(strict=True)),js)
    assert not report['errors'],report['errors'][:5]
    assert len(report['visits'])==20 and all(row[6]==0 for row in report['visits'])
    assert all(digest(ROOT/k)==v for k,v in inputs.items())
assert not work.exists()
if '--record' in sys.argv:
    assert passed
    with SELF.with_suffix('.json').open('x',encoding='utf8',newline='\n') as out:
        json.dump(dict(pin=PIN,driver=digest(SELF),browser=digest(browser),links=digest(links),input_count=len(inputs),
                       history=count,tests=sorted(tests),passed=passed,assets=len(assets),archives=len(archives),
                       archive_bytes=sum(n for n,v in archives.values()),render=render,released=True,**report),out,indent=2)
        out.write('\n')
print('released',len(report['visits']))
