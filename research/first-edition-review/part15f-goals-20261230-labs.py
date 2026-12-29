from importlib import import_module
from pathlib import Path
from fractions import Fraction as F
import json,re
from part11_proof import ROOT,HERE,sha,digest,read,save,run

SELF=Path(__file__).resolve()
PAGE='docs/zh-cn/course/15-applications/lexical-retrieval.md'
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
    files={n[len(NAME)+1:]:z.read(n) for n in names if n.startswith((NAME+'/labs/87-traceable-index/',NAME+'/labs/88-lexical-retrieval/')) or n==NAME+'/research/application-sparse-fixtures-freeze-v1.json'}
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
        if line.startswith('-r '):
            dep=(lab/line[3:]).resolve()
            assert dep==lab.parent/'87-traceable-index/requirements.txt'
            for dependency in dep.read_text('utf8').splitlines():
                key,want=dependency.split('==')
                assert version(key)==want
            continue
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
        if path=='inputs/retrieval.py':
            older=(previous/path).read_bytes()
            before=b'Path(path).read_text(encoding="utf-8").splitlines() if line.strip()'
            after=b'Path(path).read_bytes().decode("utf-8").split("\\n") if line.strip()'
            assert older.count(before)==1 and p.read_bytes()==older.replace(before,after)==(lab/'retrieval.py').read_bytes()
        else:assert p.read_bytes()==(previous/path).read_bytes(),path
    return report

from copy import deepcopy
import math
from itertools import product
chapter='labs/88-lexical-retrieval'
blocks=list(map(json.loads,re.findall(r'\x60{3}json\n(.*?)\x60{3}',page,re.S)))
assert len(blocks)==6 and len(files)==236
terms=['更新','次数','学习率']
cases={}
scores={}
def compute(view,resp):
    stats=view['statistics']
    config=view['descriptor']['scoring']
    k=F(str(config['k1']))
    b=F(str(config['b']))
    docs=view['documents']
    counts={}
    for key,d in docs.items():
        assert d['doc_id']==key
        values=Counter()
        for x in d['occurrences']:
            assert d['search_text'][x['start']:x['end']]==x['surface']
            values[x['term']]+=1
        assert values==d['tf'] and sum(values.values())==d['length']
        if values:counts[key]=values
    assert view['allowed_count']==len(docs)
    assert sorted(view['excluded_empty'])==sorted(set(docs)-set(counts))
    n=len(counts)
    length=sum(c.total() for c in counts.values())
    df=sum((Counter(c.keys()) for c in counts.values()),Counter())
    cf=sum(counts.values(),Counter())
    assert stats==dict(N=n,total_length=length,average_length=length/n if n else None,
        lengths={key:row.total() for key,row in counts.items()},df=dict(df),cf=dict(cf))
    postings={t:[dict(doc_id=key,tf=counts[key][t]) for key in sorted(counts) if counts[key][t]] for t in df}
    assert postings==view['postings']
    q=sorted({o['term'] for o in resp['query_occurrences']})
    assert q==resp['query_terms'] and resp['query_df']=={t:df[t] for t in q}
    joint={key for key,c in counts.items() if any(c[t] for t in q)}
    expected='no_searchable_documents' if not n else 'empty_query' if not q else 'no_match' if not joint else 'ok'
    assert expected==resp['status']
    assert joint=={r['doc_id'] for r in resp['ranked']} and len(joint)==len(resp['ranked'])
    assert resp['top']==resp['ranked'][:resp['request']['top_k']]
    assert resp['ranked']==sorted(resp['ranked'],key=lambda r:(-r['score'],r['doc_id']))
    def same(x,y):return math.isclose(x,y,abs_tol=2e-14,rel_tol=2e-14)
    found=[]
    for row in resp['ranked']:
        key=row['doc_id']
        B=1-b+b*F(counts[key].total()*n,length)
        assert same(float(B),row['length_normalizer'])
        assert [v['term'] for v in row['contributions']]==q
        values={}
        for entry in row['contributions']:
            t=entry['term']
            tf=counts[key][t]
            factor=F(tf)*(1+k)/(tf+k*B) if tf else 0
            assert entry['tf']==tf and entry['df']==df[t] and same(entry['tf_factor'],float(factor))
            idf=math.log((n+1)/(df[t]+.5)) if df[t] else None
            assert entry['idf'] is None if idf is None else same(idf,entry['idf'])
            values[t]=idf*float(factor) if tf else 0
            assert same(entry['contribution'],values[t])
        total=math.fsum(values.values())
        assert same(row['score'],total)
        found.append(dict(doc=key,normalizer=f'{float(B):.3f}',parts={t:f'{v:.6f}' for t,v in values.items()},total=f'{total:.6f}'))
    return found

with TemporaryDirectory(prefix='rank-') as tmp:
    top=Path(tmp).resolve()
    write(top)
    lab=top/chapter
    old=lab/'results/reference-v1'
    out=lab/'results/my-first-run'
    _,log=checked(top,'-m','unittest','discover','-s',chapter,'-p','test_retrieval.py','-v')
    assert 'Ran 6 tests ' in log and log.strip().endswith('OK')
    checked(top,chapter+'/retrieval.py','--out',str(out.relative_to(top)))
    report=confirm(lab,out,old,136)
    def get(path):return read(out/(path+'.json'))
    analyses=get('analysis-results')
    assert len(analyses)==report['analysis_cases']==21
    assert blocks[1] in [r['occurrences'] for r in analyses]
    for row in analyses:
        for occ in row['occurrences']:
            assert row['input']['text'][occ['start']:occ['end']]==occ['surface']
    assert len(get('invalid-results'))==report['actual_rejections']==report['actual_unchanged_states']==42
    assert report['actual_faults']==1
    for row in get('invalid-results'):
        assert row['state_unchanged'] and row['status']=='rejected'
    assert {'stale_retrieval','stale_index'}<={r['error'] for r in get('invalid-results')}
    scans={}
    for group,n in [('toy',24),('lab87',12)]:
        assert len(report[group+'_cases'])==n
        for entry in report[group+'_cases']:
            label=entry['case_id']
            root=group+'/'+label+'/'
            v,r=get(root+'view'),get(root+'response')
            assert get(root+'scan-comparison')['same_view_and_response']
            ranked=compute(v,r)
            scans[label]=[r['status'],len(ranked)]
            assert entry['matches']==len(ranked) and r['status']==entry['status']
            if group=='lab87':
                stage,who=label.split('-')
                base=top/'labs/87-traceable-index/results/reference-v1/stages'/stage
                pool=read(base/'candidate-pools.json')[who]
                docs={c['chunk_id']:c for c in read(base/'index.json')['chunks']}
                assert set(pool['chunk_ids'])==set(v['documents'])|set(v['excluded_empty'])
                for key,d in v['documents'].items():
                    assert docs[key]['search_text']==d['search_text'] and docs[key]['payload_sha256']==d['payload_sha256']
            if label.startswith('private-'):
                stats=v['statistics']
                scores[label]=[stats['N'],f"{stats['average_length']:.6f}",stats['df']['更新'],[[d['doc'],d['total']] for d in ranked]]
    assert scores['private-before-learner']==scores['private-after-learner']
    assert scores['private-before-teacher']!=scores['private-after-teacher']
    empty=get('toy/some-empty-documents/view')
    assert empty['allowed_count']==2 and empty['statistics']['N']==empty['statistics']['average_length']==1
    assert empty['excluded_empty']==['D-E'] and empty['documents']['D-E']['search_text']=='!?'
    assert get('toy/main/view')['postings']==blocks[2]
    assert get('toy/main/view')['descriptor']['scoring']==blocks[3]
    assert get('toy/main/response')['request']==blocks[4] and get('toy/main/response')['ranked'][0]==blocks[5]
    listings=re.findall(r'\x60{3}python\n(.*?)\x60{3}',page,re.S)
    outputs=[]
    for code in listings:
        (top/'example.py').write_text(code,'utf8')
        text,_=checked(top,'example.py')
        outputs.append(text.splitlines())
    assert len(outputs)==2 and outputs[0][:2]==['3 5',"[('D1', 1), ('D2', 1)]"]
    assert outputs[1]==['D1 1.215584','D2 1.133093','D4 0.313874']
    sys.path.insert(0,str(lab))
    import retrieval
    assert Path(retrieval.__file__).parent==lab
    sample,=[a for a in retrieval.read_lines(lab/'scenarios.jsonl') if a['case_id']=='main']
    for mask,ki,bi in product(range(8),range(3),range(3)):
        data=deepcopy(sample['input'])
        data['scoring'].update(k1=[0,1.2,2][ki],b=[0,.75,1][bi])
        engine=retrieval.Retriever.from_input(data)
        q=[t for i,t in enumerate(terms) if mask&(1<<i)]
        rid=engine.view('learner')['retrieval_id']
        req=dict(sample['request'],query='，'.join(q),retrieval_id=rid)
        got,comparison=retrieval.paired_run(engine,req)
        assert comparison['same_view_and_response'] and got['response']['query_terms']==sorted(q)
        ranked=compute(got['view'],got['response'])
        cases[f'{mask}/{ki}/{bi}']=dict(q=q,ranked=ranked,status=got['response']['status'])
    assert cases['3/1/1']['ranked'][0]['doc']=='D1' and cases['3/1/0']['ranked'][0]['doc']=='D2'
    assert cases['3/0/0']['ranked'][0]['total']==cases['3/0/0']['ranked'][1]['total']
    assert sum(round(e['contribution']*1e6) for e in blocks[5]['contributions'])==1215583
    assert round(blocks[5]['score']*1e6)==1215584
assert not top.exists()
extras=dict(archive=archive,pin=PIN,sources=sources,tests=6,artifacts=136,scans=scans,
    snippets=[sha(c.encode()) for c in listings],outputs=outputs,scores=scores,versions=report['versions'],postings=blocks[2])
save(SELF,dict(pages={PAGE:digest(ROOT/PAGE)},cases=cases,**extras))
