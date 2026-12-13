"""Resolve human notes against the frozen media table; never infer visual review."""
from hashlib import sha1, sha256
from pathlib import Path
import json
import posixpath
import re
from urllib.parse import unquote
from PIL import Image

D = Path(__file__).resolve().parent
ROOT = D.parents[1]
REPO = 'datawhalechina/llm-cookbook'
COMMIT = '92440ede735a6c450228cb924a5ee488a6ae6415'
CACHE = ROOT/'.references'/REPO
MAP = D/'systems-media-map-20261213.json'
TABLE = D/'systems-corpus-media-audit.jsonl'


def read(p):
    return json.loads(p.read_bytes())


def rows(p):
    return [json.loads(line) for line in p.read_bytes().splitlines() if line.strip()]


def sha(p):
    return sha256(p.read_bytes()).hexdigest()


def blob(p):
    raw = p.read_bytes()
    return sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()


def source(c):
    return ''.join(c['source'])


def locate(documents, target):
    results = []
    for doc in documents:
        path = doc['path']
        p = CACHE/path
        if path.endswith('.ipynb'):
            parts = [(i,source(c)) for i,c in enumerate(read(p)['cells'])]
        else:
            parts = [(None,p.read_text('utf-8-sig'))]
        for cell, section in parts:
            for line,text in enumerate(section.splitlines(),1):
                for url in re.findall(r'!\[[^\]]*\]\(([^)]+)\)',text):
                    if posixpath.normpath(posixpath.join(posixpath.dirname(path),unquote(url)))==target:
                        results.append(dict(path=path,cell=cell,line=line))
    return results


def match(notes_file, sections):
    audit = read(MAP)
    assert __debug__ and sha(TABLE)==audit['input_sha256']
    media=rows(TABLE)
    notes=rows(notes_file)
    ids={n['row'] for n in notes}
    assert len(ids)==len(notes) and all(n['note'] and n['role'] for n in notes)
    tree=read(D.parent/'manifests/datawhalechina--llm-cookbook.json')
    assert tree['commit']==COMMIT and tree['tree_complete']
    originals={r['path']:r for r in rows(D/'systems-corpus-coverage-audit.jsonl')
               if r['repository']==REPO and any(r['path'].startswith(s+'/') for s in sections)}
    assert set(originals)=={r['path'] for r in tree['files'] if any(r['path'].startswith(s+'/') for s in sections)}
    records=[]
    for path,r in originals.items():
        p=CACHE/path
        assert p.stat().st_size==r['bytes'] and blob(p)==r['blob_sha'] and r['commit']==COMMIT,path
        if not path.endswith(('.md','.py','.ipynb')):
            continue
        record=rows(D/r['ledger'])[r['ledger_line']-1]
        assert record['path']==path and record['commit']==COMMIT
        assert sha(p)==r['sha256'] and record['read_scope']==r['read_scope']
        records.append(dict(path=path,ledger=r['ledger'],line=r['ledger_line'],sha256=sha(p),
                            cells=len(read(p)['cells']) if path.endswith('.ipynb') else None))
    images=[]
    for n in notes:
        r=media[n['row']-1]
        assert n['path']==r['path'] and originals[n['path']]['blob_sha']==r['blob_sha']
        assert r['repository']==REPO and r['commit']==COMMIT and r['reading_status']=='unrecorded'
        p=CACHE/n['path']
        with Image.open(p) as im:
            im.load()
            assert getattr(im,'n_frames',1)==1 and im.format in ('JPEG','PNG')
            encoding=im.format
            size=list(im.size)
        refs=locate(records,n['path'])
        assert {v['path'] for v in refs}=={v['path'] for v in r.get('source_references',[])},n['path']
        images.append(dict(row=n['row'],blob=r['blob_sha'],sha256=sha(p),encoding=encoding,size=size,refs=refs))
    assert len(records)+len(images)==len(originals)
    return dict(repository=REPO,revision=COMMIT,license_reported=tree.get('license_reported'),
                media_table=sha(TABLE),notes_sha256=sha(notes_file),checker=sha(Path(__file__)),
                previous=records,images=images)


def progress(files):
    audit=read(MAP)
    done=[x['row'] for f in files for x in rows(D/f)]
    assert len(done)==len(set(done))
    complete=set(done)
    groups=audit['unrecorded_grouped_by_blob']
    assert complete.issubset({i for v in groups.values() for g in v for i in g})
    return dict(notes=files,paths=len(done),paths_outside_supplement=audit['unrecorded']-len(done),
                unseen_groups={key:sum(not complete.intersection(g) for g in groups[key]) for key in groups},
                other_copies=[i for v in groups.values() for g in v if complete.intersection(g)
                              for i in g if i not in complete])
