"""Recount the frozen SVG, then exercise the scoring expression on the drawing alone."""
from collections import Counter, defaultdict
from fractions import Fraction
import hashlib
import json
import math
from pathlib import Path
import re
import sqlite3
import sys
import xml.etree.ElementTree as ET

HERE = Path(__file__).resolve().parent
MAN = HERE.parent / 'manifests'
REPO = 'datawhalechina/all-in-rag'
ROOT = HERE.parents[1] / '.references' / REPO
SVG = 'docs/chapter9/images/9_1_1.svg'
RANGES = {
    'docs/chapter1/01_RAG_intro.md': [[1, 232]],
    'docs/chapter9/01_graph_rag_architecture.md': [[1, 25]],
    'docs/chapter9/02_graph_data_modeling.md': [[28, 91]],
    'code/C9/rag_modules/graph_data_preparation.py': [[179, 243]],
    'code/C9/rag_modules/graph_rag_retrieval.py': [[92, 139], [263, 351], [531, 561]],
}
NUMBER = r'-?(?:\d+\.?\d*|\.\d+)(?:e[-+]?\d+)?'


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def numbers(text):
    return tuple(float(x) for x in re.findall(NUMBER, text))


def inputs():
    manifest = json.loads((MAN/'datawhalechina--all-in-rag.json').read_bytes())
    assert manifest['commit'] == '583a61b09869bc3afc4552289171f6ec188f2c76'
    rows = {r['path']:r for r in manifest['files']}
    provenance = []
    for name in [SVG,*RANGES]:
        raw = (ROOT/name).read_bytes()
        obj = rows[name]
        assert len(raw) == obj['bytes'] and digest(raw) == obj['sha256']
        assert hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest() == obj['blob_sha']
        provenance.append(dict(file=name,sha256=obj['sha256'],lines=RANGES.get(name)))
    return provenance, ET.parse(ROOT/SVG).getroot()


def geometry(svg):
    _, _, rels, circles = svg
    assert rels.get('class') == 'layer relationships' and circles.get('class') == 'layer nodes'
    names, centers, palette = {}, {}, {}
    for group in circles:
        key = int(group.get('aria-label').removeprefix('graph-node'))
        assert key not in names and group[0].get('r') == '25'
        assert group[0].get('cx') == group[0].get('cy') == '0'
        x,y = numbers(group.get('transform'))
        centers[(x,y)] = key
        names[key] = group[1].text.strip()
        palette[key] = group[0].get('fill')
    assert len(centers) == len(names) == 120
    edges = []
    worst, nearest_other = 0, math.inf
    for group in rels:
        x, y, angle = numbers(group.get('transform'))
        src = centers[(x,y)]
        path, caption = group
        cmd = path.get('d')
        assert ''.join(re.findall(r'[A-Z]',cmd)) in ('MLALAZMLALLLLA','MLLLZMLLLLLLZ')
        # The tip is the rightmost line-to. Its target center lies to its right on the local x axis.
        points = [(float(a),float(b)) for a,b in re.findall(r'L\s+('+NUMBER+')[, ]+('+NUMBER+')',cmd)]
        tx,ty = max(points)
        length = tx + math.sqrt(25**2 - ty**2)
        u = complex(math.cos(math.radians(angle)),math.sin(math.radians(angle)))
        guess = complex(x,y) + length*u
        tip = complex(x,y) + complex(tx,ty)*u
        distances = sorted((abs(guess-complex(*pt)),key) for pt,key in centers.items())
        (error,dst),(other,_) = distances[:2]
        assert error < 1e-7 and other > 50 and src != dst
        # Independent check using intersection of the arrow tip and visible circles.
        assert [k for pt,k in centers.items() if abs(abs(tip-complex(*pt))-25)<1e-7] == [dst]
        edges.append((src,dst,caption.text))
        worst,nearest_other = max(worst,error),min(nearest_other,other)
    assert len(edges) == len({(a,b) for a,b,_ in edges}) == 1292
    full = [e for e in edges if e[2]=='SIMILAR']
    assert not any(t.endswith('…') and 'REQUIRES'.startswith(t[:-1]) for _,_,t in edges)
    steps = {k for k,c in palette.items() if c=='#57C7E3'}
    links = [(a,b) for a,b,t in edges if a in steps and b in steps]
    owners = {b:a for a,b,t in edges if b in steps and a not in steps}
    assert set(owners) == steps and all(owners[a]==owners[b] for a,b in links)
    assert all(int(names[b][2:]) == int(names[a][2:])+1 for a,b in links)
    # Show why visible text alone is not a join key.
    left = [(owner,step) for owner,step,t in edges if t=='CONTAINS_STEP' and names[step]=='步骤1']
    right = [(a,b) for a,b,t in edges if t=='NEXT_STEP' and names[a]=='步骤1']
    joined = [(s,t) for _,s in left for t,_ in right if names[s]==names[t]]
    report = dict(nodes=len(names),display_strings=len(set(names.values())),
                  truncated_node_labels=sum(s.endswith('…') for s in names.values()),
                  colors=dict(Counter(palette.values())),arrows=len(edges),
                  arrows_by_caption=dict(Counter(t for _,_,t in edges)),
                  truncated_arrow_labels=sum(t.endswith('…') for _,_,t in edges),
                  pairs=len({frozenset((a,b)) for a,b,_ in edges}),
                  similar_exact=len(full),similar_pairs=len({frozenset((a,b)) for a,b,_ in full}),
                  max_error=worst,nearest_alternative=nearest_other,
                  step_group_sizes=sorted(Counter(owners.values()).values()),within_groups=len(links),
                  first_step_join=dict(by_id=sum(a==b for a,b in joined),by_text=len(joined)))
    return names, edges, report

def compare(edges):
    # A physical edge can be traversed in both directions. Different edges remain distinct.
    adj = defaultdict(list)
    db = sqlite3.connect(':memory:')
    db.execute('CREATE TABLE link (id INTEGER, a INTEGER, b INTEGER, wanted INTEGER)')
    for i,(a,b,t) in enumerate(edges):
        wanted = int(t=='REQUIRES')
        for start,end in ((a,b),(b,a)):
            adj[start].append((i,end,wanted))
            db.execute('INSERT INTO link VALUES (?,?,?,?)',(i,start,end,wanted))
    db.execute('CREATE VIEW deg AS SELECT a, COUNT(*) AS n FROM link GROUP BY a')
    sql = """
      SELECT p.id, -1, p.b, 60+3*(d0.n+d1.n)+18*p.wanted
      FROM link p JOIN deg d0 ON d0.a=p.a JOIN deg d1 ON d1.a=p.b WHERE p.a=:s
      UNION ALL
      SELECT p.id, q.id, q.b, 30+2*(d0.n+d1.n+d2.n)+18*MAX(p.wanted,q.wanted)
      FROM link p JOIN link q ON p.b=q.a JOIN deg d0 ON d0.a=p.a
      JOIN deg d1 ON d1.a=p.b JOIN deg d2 ON d2.a=q.b
      WHERE p.a=:s AND q.b<>p.a AND p.id<>q.id
    """
    results = []
    for source in sorted(set(a for a,_,t in edges if t=='REQUIRES')):
        paths = []
        def record(vertices, first, second, bonus):
            score = (Fraction(1,len(vertices)-1) +
                     Fraction(sum(len(adj[v]) for v in vertices),10*len(vertices)) +
                     Fraction(3*bonus,10))
            assert (score*60).denominator == 1
            paths.append((first,second,vertices[-1],int(score*60)))
        for first,b,t in adj[source]:
            record([source,b],first,-1,t)
            for second,c,u in adj[b]:
                if c!=source and second!=first:
                    record([source,b,c],first,second,t or u)
        assert sorted(paths) == sorted(db.execute(sql,{'s':source}))
        target_ids = {i for i,(a,b,t) in enumerate(edges) if a==source and t=='REQUIRES'}
        for depth in (1,2):
            subset = [p for p in paths if p[1]==-1 or depth==2]
            scores = sorted((p[3] for p in subset),reverse=True)
            direct = [x[3] for x in subset if x[0] in target_ids and x[1]==-1]
            assert len(direct)==len(target_ids) and len(scores)>=20
            # No ORDER BY assumption within ties. Compare the entire cutoff with the best wanted row.
            threshold = scores[19]
            better = sum(s>threshold for s in direct)
            eligible = direct.count(threshold)
            remaining = 20 - sum(s>threshold for s in scores)
            others = scores.count(threshold)-eligible
            guaranteed = better + max(0,remaining-others)
            possible = better + min(eligible,remaining)
            assert possible == guaranteed == (14 if source==49 and depth==1 else 0)
            results.append(dict(source_graph_node=source,degree=len(adj[source]),max_hops=depth,
                                paths=len(scores),endpoints=len({p[2] for p in subset}),wanted=len(direct),
                                best_possible_rank=1+sum(s>max(direct) for s in scores),
                                top20_direct=[guaranteed,possible],cutoff_x60=scores[19],best_direct_x60=max(direct),
                                equal_to_cutoff=scores.count(scores[19])))
    db.close()
    return results


def main():
    files,svg = inputs()
    names,edges,counts = geometry(svg)
    assert counts['first_step_join']==dict(by_id=4,by_text=16)
    tests = compare(edges)
    out = dict(source=files,python=sys.version.split()[0],sqlite=sqlite3.sqlite_version,geometry=counts,
               fixture='drawing only, source fixed by chart ID, no target keyword, exact REQUIRES bonus',
               neo4j_run=False,observations=tests)
    (HERE/'rag-svg-counts-20261213.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n',
                                                       encoding='utf8',newline='\n')
    print(counts)
    print([(r['source_graph_node'],r['max_hops'],r['paths'],r['best_possible_rank']) for r in tests])


if __name__ == '__main__':
    main()
