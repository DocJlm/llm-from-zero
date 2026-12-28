"""Trace the 15 partial-only rows to actual subsequent scope evidence. No automatic promotions."""
from argparse import ArgumentParser
from functools import cache
from hashlib import sha1,sha256
from pathlib import Path
from struct import unpack
import ast
import json

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
MANIFEST=HERE.parent/'manifests'
BASE=MANIFEST/'datawhale-scope-20261227.json'
SELF=Path(__file__).resolve()
NOTES=SELF.with_suffix('.jsonl')
OUT=MANIFEST/(SELF.stem+'.json')


def read(p):
    return json.loads(p.read_bytes())


@cache
def rows(p):
    return [json.loads(line) for line in p.read_text('utf-8-sig').splitlines()]


@cache
def records(repo):
    data=read(MANIFEST/(repo.replace('/','--')+'.json'))
    assert data['repository']==repo and data['tree_complete']
    entries={e['path']:e for e in data['files']}
    assert len(entries)==len(data['files'])
    return data['commit'],entries


def hash_bytes(b):
    return sha256(b).hexdigest()


def verify(repo,path):
    rev,files=records(repo)
    entry=files[path]
    f=ROOT/'.references'/repo/path
    assert f.resolve(strict=True).is_relative_to((ROOT/'.references'/repo).resolve())
    raw=f.read_bytes()
    assert entry['bytes']==len(raw)
    assert sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==entry['blob_sha']
    return raw,dict(repository=repo,commit=rev,path=path,blob_sha=entry['blob_sha'],
                    sha256=hash_bytes(raw),bytes=len(raw))


def inspect():
    audit=rows(HERE/'systems-corpus-coverage-audit.jsonl')
    expected={248:(1920,1065),864:(2275,924),5871:(1649,1125)}
    notes=rows(NOTES)
    assert [a['prior_coverage_line'] for a in notes]==[248,256,853,864,5606,5610,5614,5656,5660,5871]
    text={}
    for a in notes:
        idx=a['prior_coverage_line']
        raw,signature=verify(a['repository'],a['path'])
        old=audit[idx-1]
        assert all(old[k]==a[k]==v for k,v in signature.items())
        assert a['observation'] and a['read_scope']
        if idx in expected:
            assert a['status']==old['reading_status']=='partial'
            assert raw[:8]==b'\x89PNG\r\n\x1a\n' and unpack('>II',raw[16:24])==expected[idx]
        else:
            text[idx]=raw.decode('utf-8-sig').splitlines()
    assert [len(text[k]) for k in (256,853,5606,5610,5614,5656,5660)]==[183,5,483,393,69,144,206]
    assert '03-convert.png' in text[256][125] and '端口映射.png' in text[853][4]
    assert [i for i,l in enumerate(text[5660],1) if 'dialogue_text.clear()' in l]==[97,180]
    assert 'send_chat(current_npc_name, message)' in text[5660][166]
    assert [l.strip().rstrip(',') for l in text[5656][35:37]]==['"npc_name": npc_name','"message": message']
    def node(key,t,line):
        found=[x for x in ast.walk(ast.parse('\n'.join(text[key]))) if isinstance(x,t) and x.lineno==line]
        assert len(found)==1
        return found[0]
    fields=node(5614,ast.ClassDef,7)
    assert [x.target.id for x in fields.body if isinstance(x,ast.AnnAssign)]==['npc_name','message']
    call=node(5610,ast.Call,121)
    assert call.func.attr=='chat' and [ast.unparse(a) for a in call.args]==['request.npc_name','request.message']
    retrieve=node(5606,ast.Call,204)
    assert retrieve.func.attr=='retrieve_memories'
    values={k.arg:ast.literal_eval(k.value) for k in retrieve.keywords if k.arg!='query'}
    assert values==dict(memory_types=['working','episodic'],limit=5,min_importance=0.3)
    assert 'agent.run(enhanced_message)' in text[5606][221]
    for n in [296,316]:
        save=node(5606,ast.Call,n)
        assert save.func.attr=='add_memory'
        assert any(k.arg=='memory_type' and ast.literal_eval(k.value)=='working' for k in save.keywords)
    return dict(image_sizes=expected,parameters=values,review=hash_bytes(NOTES.read_bytes()))


def trace():
    old=read(BASE)
    answers=[]
    ledgers=['gaia-form-20261228','baichuan-paths-20261228','diy-recorded-edges-20261228',SELF.stem]
    for repo,path,refs in old['partialOnly']:
        raw,identity=verify(repo,path)
        rev=identity['commit']
        h=identity['sha256']
        assert old['repositories'][repo]['commit']==rev
        for name,n in refs:
            a=rows(HERE/name)[n-1]
            assert (a['repository'],a['commit'],a['path'],a['status'])==(repo,rev,path,'partial')
            assert a.get('sha256',h)==h
        if repo.endswith('/all-in-rag'):
            file=HERE/'rag-arrows-20261227-views.json'
            data=read(file)
            assert rev==data['commit']
            [key]=[k for k,r in data['observed'].items() if r['path']==path and r['sha256']==h]
            where='observed.'+key
        elif repo.endswith('/base-llm'):
            file=MANIFEST/'base-crop-zero-20261226.json'
            data=read(file)
            assert data['revision']==rev and data['sources'][path]==h
            where='sources.'+path
        elif repo.endswith('/zero-to-sglang'):
            file=HERE/'sglang-playback-20261226-pages.json'
            [original]=[g for g in read(HERE/'systems-gif-evidence/index.json')['sources'] if g['source']==path]
            assert original['source_sha256']==h
            [played]=[g for g in read(file)['observations'] if g['sha256']==h]
            assert played['frames']==original['frame_count'] and played['elapsed_ms']>=played['period']
            where='observations.'+played['id']
        else:
            [(file,n,a)]=[(p,i,a) for p in (HERE/(key+'.jsonl') for key in ledgers)
                            for i,a in enumerate(rows(p),1) if (a['repository'],a['path'])==(repo,path)]
            assert all(a[k]==v for k,v in identity.items()) and a['status']=='partial'
            where='line '+str(n)
        answers.append(dict(**identity,prior=refs,followup=file.relative_to(ROOT).as_posix(),location=where,
                            followup_sha256=hash_bytes(file.read_bytes())))
    assert len(answers)==len({(r['repository'],r['path']) for r in answers})==15
    return answers


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions')
    parser=ArgumentParser()
    parser.add_argument('--write',action='store_true')
    args=parser.parse_args()
    report=dict(previous=hash_bytes(BASE.read_bytes()),driver=hash_bytes(SELF.read_bytes()),
                checked=inspect(),followups=trace(),statusChanges=0)
    content=(json.dumps(report,ensure_ascii=False,indent=2)+'\n').encode()
    if args.write:
        OUT.write_bytes(content)
    assert OUT.read_bytes()==content
    print('old rows',sum(len(r['prior']) for r in report['followups']),'paths',len(report['followups']),
          'new observations',len(rows(NOTES)),'changed grades',report['statusChanges'])
