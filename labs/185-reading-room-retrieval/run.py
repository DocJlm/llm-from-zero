"""Replay three retrieval scores and the candidate gate using Python's standard library."""
import argparse
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent
MODES={'dense':(1,0,0),'sparse':(0,1,0),'multi':(0,0,1),'hybrid':(1,.3,1)}
POOLS=('all','dense-1','sparse-1','union-1','dense-2','sparse-2','union-2')


def rank(query, mode='hybrid', pool='all'):
    cards=json.loads((HERE/'cards.json').read_bytes())
    data=json.loads((HERE/'representations.json').read_bytes())
    target=next(q['target'] for q in cards['queries'] if q['id']==query)
    results=[]
    for pair in data['pairs']:
        if pair['query']!=query: continue
        doc=pair['document']
        a,b=data['texts'][query],data['texts'][doc]
        dense=sum(x*y for x,y in zip(a['dense'],b['dense'],strict=True))
        shared={k:a['lexical'][k]*b['lexical'][k] for k in a['lexical'] if k in b['lexical']}
        winners=[max(enumerate(row),key=lambda item:item[1]) for row in pair['interactions']]
        multi=sum(value for _,value in winners)/len(winners)
        sparse=sum(shared.values())
        w1,w2,w3=MODES[mode]
        results.append(dict(document=doc,dense=dense,sparse=sparse,multi=multi,
                            shared=shared,best_document_positions=[i+1 for i,_ in winners],
                            score=w1*dense+w2*sparse+w3*multi))
    keep={r['document'] for r in results}
    if pool!='all':
        branch,limit=pool.split('-')
        branches=('dense','sparse') if branch=='union' else (branch,)
        keep=set()
        for field in branches:
            ordered=sorted(results,key=lambda r:(-r[field],r['document']))
            keep.update(r['document'] for r in ordered[:int(limit)])
    ranked=sorted((r for r in results if r['document'] in keep),key=lambda r:(-r['score'],r['document']))
    return dict(query=query,mode=mode,pool=pool,target=target,target_present=target in keep,ranking=ranked)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description='在六张阅览室卡片上复算三种相关分和候选截断')
    parser.add_argument('--query',choices=['Q1','Q2','Q3'],default='Q1')
    parser.add_argument('--mode',choices=MODES,default='hybrid')
    parser.add_argument('--pool',choices=POOLS,default='all')
    args=parser.parse_args()
    print(json.dumps(rank(args.query,args.mode,args.pool),ensure_ascii=False,indent=2))
