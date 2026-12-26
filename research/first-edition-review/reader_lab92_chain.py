"""Reconcile five active manifests in a reader tree. This module never writes the private originals."""
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile
import json

from relocation_inputs import ROOT,PUBLIC,checksum

ARCHIVE='labs/application-retrieval/application-retrieval.zip'
PIN='9c094bd01af379a523b7e23a9dbd136a6abdea24ca239ad443980427149f5300'
A='labs/91-grounded-answers/results/reference-v1/'
B='labs/92-rag-evaluation/'
LEAF=A+'invalid-checks.json'
REPORT=A+'report.json'
INDEX=B+'source-bindings.json'
COPY=B+'results/reference-v1/inputs/source-bindings.json'
SUMMARY=B+'results/reference-v1/report.json'
FREEZE='research/application-rag-eval-lab-freeze.json'
PATHS=[REPORT,INDEX,COPY,SUMMARY,FREEZE]
# The file name in Lab91 is relative to the report; Lab92 uses repository-root paths.
EDGES={
    REPORT:[('artifacts',69,LEAF)],
    INDEX:[('files',65,REPORT)],
    COPY:[('files',65,REPORT)],
    SUMMARY:[('input_file_hashes',12,INDEX),('source_file_hashes',65,REPORT),('artifacts',13,COPY)],
    FREEZE:[('files',12,INDEX)]
}


def sha(data):
    return sha256(data).hexdigest()


def changed_leaf(original,reader):
    assert len(original)==len(reader)
    diffs=[v for u,v in zip(original,reader,strict=True) if u!=v]
    assert diffs==[95]*3
    left,right=json.loads(original),json.loads(reader)
    left[10]['detail']=right[10]['detail']
    assert left==right


def reconcile(old,tree,archive):
    """Require the checked precondition. Derive every change from its referenced bytes, then compare ZIP."""
    assert set(old)==set(tree)==set(archive)==set(PATHS+[LEAF])
    assert tree[LEAF]==archive[LEAF]
    changed_leaf(old[LEAF],tree[LEAF])
    assert all(old[name]==tree[name] for name in PATHS)
    updated={LEAF:tree[LEAF]}
    checks=[]
    for name in PATHS:
        raw=tree[name]
        obj=json.loads(raw)
        substitutions={}
        for group,index,ref in EDGES[name]:
            item=obj[group][index]
            expected=ref.removeprefix(A) if name==REPORT else ref
            assert item['path']==expected and item['bytes']==len(old[ref])==len(updated[ref])
            before,after=sha(old[ref]),sha(updated[ref])
            assert before==item['sha256'] and before!=after
            assert substitutions.setdefault(before,after)==after
            item['sha256']=after
            checks.append(dict(file=name,field=f'{group}/{index}/sha256',target=ref,
                               original=before,reader=after,bytes=item['bytes']))
        # Only substitute full digest tokens in this verified object, retaining its exact layout.
        for before,after in substitutions.items():raw=raw.replace(before.encode(),after.encode())
        assert json.loads(raw)==obj and len(raw)==len(tree[name]) and raw==archive[name],name
        updated[name]=raw
    assert updated[INDEX]==updated[COPY] and updated==archive and len(checks)==7
    return {key:updated[key] for key in PATHS},checks


def archived(package):
    assert checksum(package)==PIN
    with ZipFile(package) as z:
        return {n:z.read('application-retrieval/'+n) for n in PATHS+[LEAF]}


def control():
    old={n:(ROOT/n).read_bytes() for n in PATHS+[LEAF]}
    archive=archived(PUBLIC/ARCHIVE)
    tree={**old,LEAF:archive[LEAF]}
    _,rows=reconcile(old,tree,archive)
    for name in tree:
        try:
            reconcile(old,{**tree,name:tree[name]+b'\n'},archive)
        except AssertionError:continue
        raise AssertionError('unexpected changed input '+name)
    print(len(rows),'digest fields;',len(tree),'altered inputs refused')


if __name__=='__main__':
    if not __debug__:raise RuntimeError('Enable assertions')
    control()
