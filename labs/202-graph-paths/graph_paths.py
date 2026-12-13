"""Lab 202. Trace the row IDs, rank candidates, then check the cited path."""
import argparse
import itertools
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
GRAPH = json.loads((HERE/'cards.json').read_bytes())


def search(join='name', hops=2, require=False, missing=False):
    if join not in ('name', 'id') or hops not in (2, 3):
        raise ValueError('use name or id and two or three hops')
    rows = [r for r in GRAPH['rows'] if not (missing and r[0]=='03')]
    names = GRAPH['names']
    candidates = []

    def key(node):
        return node if join=='id' else names[node]

    def follow(node, path):
        if node in GRAPH['places']:
            last_is_class = path[-1][2]=='上课地点'
            if require and not last_is_class:
                return
            incoming = sum(end==node for _,_,_,end in rows)
            continuous = all(a[3]==b[1] for a,b in zip(path,path[1:]))
            relevant = [r[2] for r in path]==['开设','上课地点']
            candidates.append(dict(
                rows=[r[0] for r in path], place=node, score=incoming+int(last_is_class),
                continuous=continuous, supported=continuous and relevant))
            return
        if len(path)==hops:
            return
        for row in rows:
            if key(node)==key(row[1]):
                follow(row[3],path+[row])

    follow(GRAPH['start'],[])
    candidates.sort(key=lambda p:(-p['score'],p['rows']))
    # Keep all top-score ties. This check sees only the delivered group.
    top = [p for p in candidates if p['score']==candidates[0]['score']]
    supported = sorted({p['place'] for p in top if p['supported']})
    return dict(join=join,hops=hops,require=require,missing=missing,
                candidates=candidates,delivered=[p['place'] for p in top],
                answer=names[supported[0]] if len(supported)==1 else '资料不足')


def cases():
    return [search(*args) for args in itertools.product(('name','id'),(2,3),(False,True),(False,True))]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--join',choices=('name','id'),default='name')
    parser.add_argument('--hops',type=int,choices=(2,3),default=2)
    parser.add_argument('--require',action='store_true',help='只保留最后一步是上课地点的路径')
    parser.add_argument('--missing',action='store_true',help='查找前移除记录 03')
    parser.add_argument('--check',action='store_true',help='核对全部 16 组结果')
    args = parser.parse_args()
    if args.check:
        results = cases()
        if results != json.loads((HERE/'observed.json').read_bytes()):
            raise SystemExit('与对照记录不同，请核查输入和实现。')
        print('16 组结果一致')
        return
    result = search(args.join,args.hops,args.require,args.missing)
    print(GRAPH['question'])
    for path in result['candidates']:
        label = GRAPH['names'][path['place']]
        why = '编号断开' if not path['continuous'] else '能支持' if path['supported'] else '关系不符'
        print(' → '.join(path['rows']),label,path['score'],'分',why)
    print('第一名（含并列）', [GRAPH['names'][k] for k in result['delivered']])
    print('只核第一名后可答',result['answer'])


if __name__ == '__main__':
    main()
