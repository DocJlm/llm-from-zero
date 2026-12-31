"""Partition exactly the reviewed history at existing commits. No ref updates, uploads or pack files."""
from importlib import import_module
from pathlib import Path
from collections import Counter
import sys
from part17_reader_zip import HERE,read,write,digest
edition=import_module('reader-scores-20261231-history')
git=edition.git
SELF=Path(__file__).resolve()
TREE=HERE/'reader-scores-20261231-tree.json'
RECEIPT=HERE/'reader-scores-20261231-receipt.json'
OUTPUT=SELF.with_suffix('.json')
LIMIT=950_000_000

def inventory(repo):
    raw=git(repo,'rev-list','--objects','--no-object-names','HEAD')
    meta=git(repo,'cat-file','--batch-check=%(objectname) %(objecttype) %(objectsize)',data=raw)
    table={k:(t,int(n)) for k,t,n in map(str.split,meta.decode().splitlines())}
    assert len(table)==len(raw.splitlines())==140890
    return table


def changes(repo,table):
    stream=git(repo,'log','--reverse','--raw','--no-renames','--no-abbrev','--root','--format=%H','HEAD')
    chain=[]
    seen=set()
    for line in stream.splitlines():
        if not line:continue
        if not line.startswith(b':'):
            tip=line.decode()
            assert table[tip][0]=='commit'
            chain.append((tip,[]))
            continue
        new=line.split(b'\t',1)[0].split()[3].decode()
        if new=='0'*40 or new in seen:continue
        assert table[new][0]=='blob'
        seen.add(new)
        chain[-1][1].append(new)
    assert seen=={k for k,(kind,_) in table.items() if kind=='blob'}
    assert [tip for tip,_ in chain]==git(repo,'rev-list','--reverse','--first-parent','HEAD').decode().splitlines()
    assert len(chain)==2318
    return chain

def compute(work):
    edition.paired(work)
    record=read(work/'update.json')
    repo=work/'incoming.git'
    tip=git(repo,'rev-parse','HEAD').decode().strip()
    assert tip==record['candidate'] and not git(repo,'remote')
    table=inventory(repo)
    assert edition.trial.summary(set(table))==record['reachable']
    chain=changes(repo,table)
    blocked,_=edition.run.h.verify.verify()
    assert not blocked&table.keys()
    batches=[]
    start=0
    weight=0
    for i,(commit,new) in enumerate(chain):
        extra=sum(table[k][1] for k in new)
        if weight and weight+extra>LIMIT:
            batches.append((start,i))
            start=i
            weight=0
        weight+=extra
    batches.append((start,len(chain)))
    rows=[]
    seen=set()
    for start,end in batches:
        stop=chain[end-1][0]
        previous=chain[start-1][0] if start else None
        spec=previous+'..'+stop if start else stop
        delta=set(git(repo,'rev-list','--objects','--no-object-names',spec).decode().splitlines())
        section=chain[start:end]
        assert delta.isdisjoint(seen) and delta<=table.keys()
        assert {k for k in delta if table[k][0]=='blob'}=={obj for _,items in section for obj in items}
        assert {k for k in delta if table[k][0]=='commit'}=={item for item,_ in section}
        seen.update(delta)
        totals=Counter()
        for key in delta:
            kind,size=table[key]
            totals[kind]+=size
        row=dict(base=previous,last=stop,firstNumber=start+1,lastNumber=end,
                 counts=Counter(table[k][0] for k in delta),raw=dict(totals),
                 rawTotal=sum(totals.values()),ids=edition.trial.summary(delta))
        print(end,len(delta),row['rawTotal'],flush=True)
        rows.append(row)
    assert seen==table.keys()
    return dict(program=digest(SELF),author=record['private'],reader=tip,tree=record['tree'],
                reachable=record['reachable'],treeMeasurement=digest(TREE),uploaded=False,packMeasured=False,
                objectLimit=LIMIT,raw=sum(n for _,n in table.values()),objects=len(table),segments=rows)

def check(info,record):
    single=read(TREE)
    assert single['program']==digest(TREE.with_suffix('.py')) and digest(TREE)==info['treeMeasurement']
    assert single['tree']==info['tree']==record['tree'] and info['author']==record['private']==edition.PIN
    assert info['reader']==single['tip']==record['candidate'] and info['reachable']==record['reachable']
    assert not single['savedPack'] and not single['uploaded'] and not single['commitsIncluded']
    assert single['bytes']==10624175641>single['singlePushLimit']==2**31
    assert info['program']==digest(SELF) and not info['uploaded'] and not info['packMeasured']
    assert info['objectLimit']==LIMIT
    total=Counter()
    count=0
    base=None
    for row in info['segments']:
        assert row['base']==base and row['firstNumber']==count+1
        assert row['lastNumber']-count==row['counts']['commit']>0
        assert row['raw']['blob']<=LIMIT
        assert 0<sum(row['raw'].values())==row['rawTotal']<1_900_000_000
        total.update(row['counts'])
        count=row['lastNumber']
        base=row['last']
    assert count==record['commits']==2318 and base==info['reader']
    assert total==dict(commit=2318,tree=27925,blob=110647) and sum(total.values())==record['objects']==info['objects']
    assert sum(row['rawTotal'] for row in info['segments'])==info['raw']==14973653832


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    if len(sys.argv)>1:
        work=Path(sys.argv[1]).resolve(strict=True)
        info=compute(work)
        check(info,read(work/'update.json'))
        write(work/'segments.json',info)
    else:
        info=read(OUTPUT)
        joined=read(RECEIPT)
        assert joined['released'] and joined['build']['manifest']==read(TREE)['manifest']
        check(info,joined['update'])
    print(len(info['segments']),info['raw'],max(row['rawTotal'] for row in info['segments']),flush=True)
