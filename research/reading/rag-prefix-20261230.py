"""Reconcile two frozen CSVs; contrast a saved prefix with separate retrievals on invented page lists."""
import ast
from hashlib import sha256
from importlib import import_module
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import json
import sys

lookup=import_module('datawhale-sparse-20261230')
prior=import_module('rag-chunk-order-20261228')
ROOT=lookup.ROOT
SELF=Path(__file__).resolve()
SNAP=ROOT/'.references'/prior.REPO
INDEX='research/manifests/datawhalechina--llm-universe.json'
BASE='93c1ff4131883aa282f494c29757005219af7ca8'


def digest(raw):
    return sha256(raw).hexdigest()


def recover():
    saved=lookup.git('show',BASE+':'+INDEX)
    stage=lookup.git('ls-files','-t','--stage','-z','--',INDEX).decode().rstrip(chr(0))
    meta,key=stage.split(chr(9))
    flag,mode,oid,n=meta.split()
    assert key==INDEX and mode=='100644' and n=='0'
    data,_=lookup.tracked(ROOT/INDEX,saved,flag,oid)
    assert prior.HERE.read_bytes()==lookup.git('show',BASE+':'+prior.HERE.relative_to(ROOT).as_posix())
    # Keep the original reader intact. Only its manifest root moves; all eight inputs are from SNAP.
    with TemporaryDirectory(dir=ROOT/'tmp',prefix='prefix-input-') as tmp:
        path=Path(tmp)/INDEX
        path.parent.mkdir(parents=True)
        path.write_bytes(data)
        with patch.object(prior,'ROOT',Path(tmp)):
            actual=prior.collect([SNAP])
    assert not Path(tmp).exists()
    encoded=(json.dumps(actual,ensure_ascii=False,indent=2,sort_keys=True)+'\n').encode()
    assert encoded==prior.MANIFEST.read_bytes()==lookup.git('show',BASE+':'+prior.MANIFEST.relative_to(ROOT).as_posix())
    return actual,digest(encoded)


def structure(name,score,builder):
    cells=json.loads((SNAP/prior.FOLDER/name).read_bytes())['cells']
    tree=ast.parse(prior.source(cells,score))
    fn,=[node for node in tree.body if isinstance(node,ast.FunctionDef)]
    assert fn.name=='calculat_recall' and [v.arg for v in fn.args.args]==['k','vectordb']
    loop,=[q for q in fn.body if isinstance(q,ast.For)]
    call,=[q for q in ast.walk(loop) if isinstance(q,ast.Call) and ast.unparse(q.func)=='vectordb.similarity_search']
    assert ast.unparse(call)=='vectordb.similarity_search(query, k=k)'
    tree=ast.parse(prior.source(cells,builder))
    expr,=[q for q in ast.walk(tree) if isinstance(q,ast.ListComp) and
           isinstance(q.elt,ast.Call) and ast.unparse(q.elt.func)=='calculat_recall']
    assert ast.unparse(expr.elt)=='calculat_recall(i, vectordb)'
    generator,=expr.generators
    assert ast.unparse(generator.target)=='i' and not generator.ifs
    depths=ast.literal_eval(generator.iter)
    assert depths==[1,3,5,10]
    return dict(notebook=name,scorer=score,callSite=builder,depths=depths)


def compare(rows):
    # Each row contains a question number, a target page, a top-1 list and a top-3 list.
    assert len({i for i,*_ in rows})==len(rows)
    assert all(len(first)==1 and len(later)==3 for _,_,first,later in rows)
    counts=dict(both=0,lost=0,gained=0,neither=0)
    for _,page,first,later in rows:
        counts[{(1,1):'both',(1,0):'lost',(0,1):'gained',(0,0):'neither'}[page in first,page in later]]+=1
    return counts


def run():
    saved,old=recover()
    calls=[structure(prior.METHOD,6,8),structure(prior.LENGTH,7,8)]
    a,b=saved['counts'][prior.TABLE_A]['recursive_chunk'][:2]
    total=saved['eligible']
    assert (a,b,total)==(69,76,110)
    # An independent enumeration starts with the possible numbers of shared hits.
    groups=[dict(both=q,lost=a-q,gained=b-q,neither=total-a-b+q) for q in range(min(a,b),-1,-1)
            if total-a-b+q>=0]
    cases=[]
    for lost in range(b+1):
        gained=b-a+lost
        if lost>a or gained>total-a:continue
        rows=[]
        for i in range(total):
            before=i<a
            after=lost<=i<a+gained
            rows.append((i,8,[8 if before else 6],[8,6,3] if before and after else
                        [6,8,3] if after else [6,3,7]))
        counts=compare(rows)
        assert counts['lost']==lost and counts['gained']==gained
        cases.append(counts)
    assert cases==groups and len(cases)==35
    assert groups[5]==dict(both=64,lost=5,gained=12,neither=29)
    examples=[(1,8,[8],[6,3,7]),(2,7,[6],[6,7,3]),(3,3,[8],[8,6,3])]
    rerun=compare(examples)
    prefix=compare([(i,p,top[:1],top) for i,p,_,top in examples])
    assert rerun==dict(both=0,lost=1,gained=2,neither=0)
    assert prefix==dict(both=0,lost=0,gained=2,neither=1)
    # No loss does not imply identical first items. Count every possible four-page list with repetition.
    checks=swapped=0
    for page,first,*three in product((3,6,7,8),repeat=5):
        item=compare([(1,page,[first],three)])
        if first==three[0]:
            assert not item['lost']
            checks+=1
        elif first==page and item['both']:
            swapped+=1
    assert checks==256 and swapped==84
    return dict(driver=digest(SELF.read_bytes()),earlier=old,source=prior.PIN,inputs=len(saved['files']),
                calls=calls,totals=[a,b],questions=total,possible=groups,example=examples,rerun=rerun,
                prefix=prefix,prefixChecks=checks,reorderedHits=swapped,upstreamExecuted=False,
                observedIndividualRankings=False,temporaryCopyRemoved=True)


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    report=run()
    data=(json.dumps(report,indent=2,ensure_ascii=False)+'\n').encode()
    output=SELF.with_suffix('.json')
    if sys.argv[1:]==['--save']:
        with output.open('xb') as fp:fp.write(data)
    assert output.read_bytes()==data
    print(report['totals'],len(report['possible']),report['rerun'],report['prefixChecks'],report['reorderedHits'])
