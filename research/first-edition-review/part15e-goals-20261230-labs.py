from importlib import import_module
from pathlib import Path
from fractions import Fraction as F
import json,re
from part11_proof import ROOT,HERE,sha,digest,read,save,run

SELF=Path(__file__).resolve()
PAGE='docs/zh-cn/course/15-applications/traceable-index.md'
if not __debug__:raise ValueError('Enable assertions')
page=(ROOT/PAGE).read_text('utf8')

from io import BytesIO
from zipfile import ZipFile
from tempfile import TemporaryDirectory
import sys,subprocess
PIN='87e20c30ef789d861c5c4b35b74dac1c5a97a84d'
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
    files={n[len(NAME)+1:]:z.read(n) for n in names if n.startswith(NAME+'/labs/87-traceable-index/') or n==NAME+'/research/application-index-fixtures-freeze-v1.json'}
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

from importlib.metadata import version
from collections import Counter
def confirm(lab,out,previous,count):
    for line in (lab/'requirements.txt').read_text('utf8').splitlines():
        if not line.strip() or line.startswith('#'):continue
        k,want=line.split('==')
        assert version(k)==want,(k,want)
    report=read(out/'report.json')
    original=read(previous/'report.json')
    assert original.keys()==report.keys()
    for k,v in report.items():
        if k not in ('created_utc','started_utc','elapsed_seconds','artifacts','stats'):
            assert original[k]==v,k
    if 'stats' in report:
        assert {k:v for k,v in report['stats'].items() if not k.endswith('seconds')}=={k:v for k,v in original['stats'].items() if not k.endswith('seconds')}
    artifacts=report['artifacts']
    key=lambda r:r.get('path') or r['file']
    assert len({key(r) for r in artifacts})==len(artifacts)==count
    assert {key(r) for r in original['artifacts']}=={key(r) for r in artifacts}
    for row in artifacts:
        path=key(row)
        p=out/path
        assert p.resolve(strict=True).is_relative_to(out)
        assert p.stat().st_size==row['bytes'] and digest(p)==row['sha256']
        assert p.read_bytes()==(previous/path).read_bytes(),path
    return report

def project(read_json,read_file):
    raw={row['path']:read_file('inputs/sources/'+row['path']).decode('utf8') for row in read_json('inputs/source-manifest')['sources']}
    paths={(row['source']['doc_id'],row['source']['source_revision']):row['path'] for row in read_json('inputs/source-manifest')['sources']}
    snapshots=[]
    for n in range(4):
        snap=read_json('stages/S'+str(n)+'/index')
        chunks=[]
        for c in snap['chunks']:
            doc=c['body']['source']['doc_id']
            version=c['body']['source']['source_revision']
            pieces=[[role,span['start_codepoint'],span['end_codepoint']] for role,span in [
                ('body',c['body']),*((b['role'],b['span']) for b in c['context'])]]
            chunks.append(dict(doc=doc,file=paths[doc,version],allow=c['access']['allow_groups'],pieces=pieces))
        snapshots.append(chunks)
    return dict(raw=raw,snapshots=snapshots)

def normalize(raw):
    s=raw.decode('utf8')
    assert not s.startswith('\ufeff') and '\x00' not in s
    parts=re.findall(r'\r\n|[\s\S]',s)
    text=''.join('\n' if v.startswith('\r') else v for v in parts)
    boundaries=[0]
    for unit in parts:boundaries.append(boundaries[-1]+len(unit.encode()))
    assert text==s.replace('\r\n','\n').replace('\r','\n')
    return dict(text=text,boundaries=boundaries,raw_sha256=sha(raw),normalized_sha256=sha(text.encode()))

blocks=list(map(json.loads,re.findall(r'\x60{3}json\n(.*?)\x60{3}',page,re.S)))
assert len(blocks)==12 and len(files)==88
units=normalize(blocks[1].encode())
bounds=units['boundaries']
assert bounds==blocks[2]==blocks[11]==[0,3,4,8,9,11,13,16]
scores={}
for i in range(7):
    for j in range(i+1,8):
        data=blocks[1].encode()[bounds[i]:bounds[j]]
        assert normalize(data)['text']==units['text'][i:j]
        scores[f'{i}/{j}']=[bounds[i],bounds[j],data.decode(),data.hex(' ')]
chapter='labs/87-traceable-index'
cases={}
with TemporaryDirectory(prefix='spans-') as tmp:
    top=Path(tmp).resolve()
    write(top)
    lab=top/chapter
    old=lab/'results/reference-v1'
    out=lab/'results/my-first-run'
    _,log=checked(top,'-m','unittest','discover','-s',chapter,'-p','test_index.py','-v')
    assert 'Ran 6 tests ' in log and log.strip().endswith('OK')
    checked(top,chapter+'/index.py','--out',str(out.relative_to(top)))
    report=confirm(lab,out,old,55)
    def get(k):return read(out/(k+'.json'))
    def data(k):return (out/k).read_bytes()
    assert len(list(p for p in (out/'inputs').rglob('*') if p.is_file()))==29
    assert all(p.read_bytes()==(lab/p.relative_to(out/'inputs')).read_bytes() for p in (out/'inputs').rglob('*') if p.is_file())
    assert project(get,data)==read(ROOT/'docs/.vitepress/theme/data/span-trail.json')
    code,=re.findall(r'\x60{3}python\n(.*?)\x60{3}',page,re.S)
    (top/'example.py').write_text(code,'utf8')
    output,_=checked(top,'example.py')
    assert output.strip()=='card-v1 30 118'
    paths={(r['source']['doc_id'],r['source']['source_revision']):r['path'] for r in get('inputs/source-manifest')['sources']}
    assert len(paths)==9 and blocks[4]==get('inputs/location.schema')
    actors=get('inputs/profiles')['actors']
    assert actors==blocks[7]
    assert blocks[6]==get('stages/S1/update') and blocks[10]==get('active')
    assert blocks[8]==get('stages/S1/candidate-pools')['learner']['request']
    spans=0
    pools=[]
    for i,meta in enumerate(report['stages']):
        key='stages/S'+str(i)+'/'
        index=get(key+'index')
        chunks=index['chunks']
        assert meta['stage']=='S'+str(i) and meta['full_rebuild_equal'] and get(key+'full-rebuild')['snapshot']==index
        assert len(chunks)==meta['chunks']==[14,14,15,18][i]
        assert len(index['sources'])==meta['source_count']==[7,7,8,8][i]
        assert [meta[k] for k in ['parse_calls','parse_hits','chunk_calls','chunk_hits']]==[[6,1,6,1],[2,5,2,5],[0,8,0,8],[0,8,8,0]][i]
        if i==0:
            assert index['pipeline']==blocks[9] and chunks[0]==blocks[5]
            assert chunks[0]['payload_sha256']==chunks[3]['payload_sha256'] and chunks[0]['chunk_id']!=chunks[3]['chunk_id']
            assert chunks[10]['search_codepoints']==94 and chunks[10]['body_codepoints']==43
            assert chunks[11]['body_codepoints']==88 and 'oversize' in chunks[11]['warnings']
        m={}
        for entry in get(key+'source-artifacts'):
            src=entry['source']
            path=paths[src['doc_id'],src['source_revision']]
            raw=data('inputs/sources/'+path)
            normalized=normalize(raw)
            assert normalized==entry['normalized']
            m[src['doc_id']]=path,raw,normalized
        def check_span(location):
            src=location['source']
            path,raw,norm=m[src['doc_id']]
            assert path==paths[src['doc_id'],src['source_revision']]
            assert all(location[k]==norm[k] for k in ['raw_sha256','normalized_sha256'])
            a,b=location['start_codepoint'],location['end_codepoint']
            left,right=location['start_byte'],location['end_byte']
            assert 0<=a<b<=len(norm['text'])
            assert [norm['boundaries'][v] for v in [a,b]]==[left,right]
            piece=raw[left:right]
            assert norm['text'][a:b]==location['text']==normalize(piece)['text']
            return [a,b,left,right,sha(piece)]
        if i==0:
            assert blocks[3]['source']==blocks[0]
            check_span(blocks[3])
        sizes=[]
        for who,r in get(key+'candidate-pools').items():
            candidates=[c for c in chunks if set(actors[who]['groups'])&set(c['access']['allow_groups'])]
            assert sorted(c['chunk_id'] for c in candidates)==sorted(r['chunk_ids'])
            assert sorted({c['body']['source']['doc_id'] for c in candidates})==sorted(r['doc_ids'])
            sizes.append(len(candidates))
        pools.append(sizes)
        for j,c in enumerate(chunks):
            parts=[c['body'],*[z['span'] for z in c['context']]]
            positions=[check_span(v) for v in parts]
            spans+=len(positions)
            search='\n'.join(v['text'] for v in parts[1:]+parts[:1])
            assert search==c['search_text'] and sha(search.encode())==c['payload_sha256']
            assert len(search)==c['search_codepoints'] and len(search.encode())==c['search_utf8_bytes']
            cases[f'{i}/{j}']=dict(file=m[c['body']['source']['doc_id']][0],allow=c['access']['allow_groups'],
                positions=positions,search=c['payload_sha256'],size=len(search))
    assert spans==157 and len(cases)==61 and pools==[[13,14,0],[13,13,0],[14,14,0],[17,17,0]]
    assert len(get('boundary-results'))==8 and all(r['status']=='accepted' for r in get('boundary-results'))
    for k,n in [('invalid-results',30),('cache-fault-results',4)]:
        assert len(get(k))==n and all(r['actual_error'] and r['state_unchanged'] for r in get(k))
assert not top.exists()
extras=dict(archive=archive,pin=PIN,sources=sources,tests=6,listing=sha(code.encode()),artifacts=55,stages=report['stages'],
    scores=scores,spans=spans,pools=pools,versions=report['versions'],checks=[8,30,4])
save(SELF,dict(pages={PAGE:digest(ROOT/PAGE)},cases=cases,**extras))
