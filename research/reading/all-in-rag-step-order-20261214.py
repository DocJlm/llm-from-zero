"""Match two source branches before enumerating adjacent step pairs from the frozen CSV files."""
from collections import Counter,defaultdict
import csv
from io import StringIO
import re

from systems_attachment_evidence import Attachments,cache,media

IDS = [4006,4007]
PREVIOUS = media.MAN/"hello-gpu-profile-tables-20261214.json"
PIN = "58a3a6259d1462c016951db2a5ee28e6e62f6b3f5d1396e8c38edcaf6546d582"


def table(b,i):
    header,*rows = csv.reader(StringIO(b.raw(i).decode('utf-8-sig')))
    assert len(set(header))==len(header)
    return [dict(zip(header,r,strict=True)) for r in rows]


def check(b):
    assert 'by-nc-sa/4.0' in b.raw(3224).decode()
    stmt = b.raw(4005).decode()
    reader = b.raw(3329).decode()
    assert 's2.stepNumber = s1.stepNumber + 1' in stmt and '[:NEXT_STEP' in stmt
    assert "WHERE r.nodeId >= '200000000'" in reader
    assert 'ORDER BY COALESCE(c.stepOrder, s.stepNumber, 999)' in reader
    nodes,edges = table(b,4006),table(b,4007)
    refs = {n['nodeId']:n for n in nodes}
    assert len(refs)==len(nodes)==5760 and len(edges)==6055
    tags = Counter(n['labels'] for n in nodes)
    recipes = {k:v for k,v in refs.items() if v['labels']=='Recipe'}
    assert len(recipes)==323 and [k for k,v in recipes.items() if not v['filePath']]==['200000000']
    assert all(len(k)==9 and k.isdecimal() and k>='200000000' for k in recipes)
    paths = {n['filePath'].replace('\\','/') for n in recipes.values() if n['filePath']}
    prefix = 'data/C8/cook/'
    docs = {v['path'][len(prefix):] for v in b.rows.values()
            if v['repository']==b.rows[4006]['repository'] and
            v['path'].startswith(prefix+'dishes/') and v['path'].endswith('.md')}
    assert len(paths)==322 and not paths-docs and docs-paths=={'dishes/template/示例菜/示例菜.md'}
    assert [k for k,v in recipes.items() if v['name']=='陈皮排骨汤']==['201003873','201004002']
    counts = Counter()
    pairs,keys,rel = set(),set(),set()
    targets = dict(zip(['80100000'+k for k in '1345'],
                       ['Ingredient','CookingStep','RecipeCategory','DifficultyLevel']))
    steps = defaultdict(dict)
    for e in edges:
        a,c,r,t = (e[k] for k in ['startNodeId','endNodeId','relationshipId','relationshipType'])
        pairs.add((a,c))
        keys.add((a,r))
        rel.add(r)
        assert a in recipes and refs[c]['labels']==targets[t]
        counts[targets[t]]+=1
        if t=='801000003':
            num = float(e['step_order'])
            assert num==float(refs[c]['stepNumber']) and num.is_integer()
            steps[a][c]=int(num)
    assert len(steps)==322 and len(pairs)==len(keys)==6055 and len(rel)==257
    assert counts==dict(Ingredient=2905,CookingStep=2514,RecipeCategory=314,DifficultyLevel=322)
    special, = [k for k,d in steps.items() if sorted(d.values())!=list(range(1,len(d)+1))]
    assert special=='201003558' and prefix+refs[special]['filePath'].replace('\\','/')==b.rows[3750]['path']
    original = b.raw(3750).decode('utf-8-sig').split('## 操作\n')[1].split('\n## 附加内容')[0]
    groups = original.split('### ')[1:]
    assert len(groups)==2 and '平底锅' in groups[0] and '微波炉' in groups[1]
    normalize = lambda x:re.sub(r'[\s「」]','',x)
    method = {}
    for label,group in enumerate(groups):
        bullets = [normalize(s[2:]) for s in group.splitlines() if s.startswith('- ')]
        assert len(bullets)==5
        for num,bullet in enumerate(bullets,1):
            cid, = [c for c,n in steps[special].items() if n==num and normalize(refs[c]['description'])==bullet]
            assert cid not in method
            method[cid]=label
    assert set(method)==steps[special].keys()

    def walk(d,guard):
        arcs = {(a,c) for a,n in d.items() for c,m in d.items() if m==n+1 and
                (not guard or method[a]==method[c])}
        routes = {(a,) for a,n in d.items() if n==1}
        for _ in range(4):
            routes = {r+(c,) for r in routes for a,c in arcs if a==r[-1]}
        return arcs,routes

    raw,all_paths = walk(steps[special],False)
    safe,valid = walk(steps[special],True)
    assert len(raw)==16 and len(safe)==8 and safe<raw
    assert len(all_paths)==32 and len(valid)==2 and valid<all_paths
    switches = Counter(sum(method[x]!=method[y] for x,y in zip(p,p[1:])) for p in all_paths)
    assert switches=={0:2,1:8,2:12,3:8,4:2}
    return dict(labels=tags,recipe_files=len(paths),distinct_relation_ids=len(rel),
                distinct_source_id_pairs=len(keys),target_counts=counts,exception=special,
                source_step_groups=[sorted(c for c in method if method[c]==k) for k in range(2)],
                before_after_edges=[len(raw),len(safe)],before_after_paths=[len(all_paths),len(valid)],
                method_switches=dict(sorted(switches.items())),ran_database=False)


if __name__=='__main__':
    with cache.detached():
        batch = Attachments(__file__,IDS,PREVIOUS,PIN)
        batch.finish(check(batch))
