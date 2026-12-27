"""Check the actual arrows in one pinned SVG separately from the CSV rows and Cypher."""
from collections import Counter, defaultdict
import csv
from hashlib import sha256
from importlib import import_module
from io import StringIO
import json
from math import cos, sin, radians, hypot
from pathlib import Path
import re
import sqlite3
from xml.etree.ElementTree import fromstring

HERE = Path(__file__).resolve()
SRC = import_module("datawhale-sites-20261227")
PIN = "583a61b09869bc3afc4552289171f6ec188f2c76"
IMAGE = "docs/chapter9/images/9_1_1.svg"
BASE = "data/C9/cypher/"


def inputs():
    doc = SRC.files()["all-in-rag"]
    assert doc["commit"] == PIN
    files = {f["path"]: f for f in doc["files"]}
    data = {}
    stamps = {}
    for path in [IMAGE, BASE + "nodes.csv", BASE + "relationships.csv", BASE + "neo4j_import.cypher"]:
        ref = files[path]
        raw = SRC.load(doc, ref)
        SRC.verify(raw, ref)
        stamps[path] = dict(blob=ref["blob_sha"], bytes=len(raw), sha256=SRC.sha(raw))
        data[Path(path).name] = raw.decode("utf-8-sig")
    note = HERE.with_name("systems-media-context-coverage.jsonl").read_text("utf-8-sig").splitlines()[2162]
    prior = json.loads(note)
    assert prior["commit"] == PIN and prior["path"] == IMAGE
    assert prior["reading_status"] == "partial" and prior["sha256"] == stamps[IMAGE]["sha256"]
    return data, stamps


def numbers(value):
    return list(map(float, re.findall(r"-?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?", value)))


def text(group):
    caption, = [c for c in group if c.tag.endswith("}text")]
    return "".join(caption.itertext()).strip()


def endpoint(edge, positions):
    # Work in the rotated local frame. Every node has r=25 in this export.
    x, y, angle = numbers(edge.attrib["transform"])
    start = positions[x, y]
    theta = radians(angle)
    c, s = cos(theta), sin(theta)
    path = edge[0].attrib["d"]
    kind = re.sub("[^A-Za-z]", "", path)
    assert kind in ("MLALAZMLALLLLA", "MLLLZMLLLLLLZ"), kind
    points = [numbers(z) for z in re.findall(r"L\s+[^ALMZ]+", path)]
    tip_x, tip_y = max(points)
    assert sum(p[0] == tip_x for p in points) == 1
    hits = []
    for (i, j), dest in positions.items():
        dx, dy = i - x, j - y
        along, across = dx*c + dy*s, dy*c - dx*s
        if along <= tip_x:
            continue
        radius = hypot(along-tip_x, across-tip_y)
        if abs(across) < 1e-7 and abs(radius-25) < 1e-7:
            hits.append(dest)
    assert len(hits) == 1, (start, hits)
    return start, text(edge), hits[0], "curve" if "A" in kind else "line"

def summarize(edges):
    pairs = {(a,b) for a,t,b,_ in edges if t == "SIMILAR"}
    short = {(a,b) for a,t,b,_ in edges if t == "SIMI…"}
    assert short == {(7,15), (15,7)}
    assert len(pairs) == 998
    single = sorted([a,b] for a,b in pairs if (b,a) not in pairs)
    assert single == [[n,47] for n in range(33,47)]
    db = sqlite3.connect(":memory:")
    try:
        db.execute("create table arrow(src integer, label text, dst integer, style text, primary key(src,dst))")
        db.executemany("insert into arrow values(?,?,?,?)", edges)
        reciprocal, = db.execute("""
            select count(*) from arrow e join arrow r
            on e.src=r.dst and e.dst=r.src and e.label=r.label
            where e.label='SIMILAR' and e.src < e.dst
        """).fetchone()
        audit = db.execute("""
            select e.src, e.dst from arrow e left join arrow r
            on e.src=r.dst and e.dst=r.src and e.label=r.label
            where e.label='SIMILAR' and r.src is null order by e.src, e.dst
        """).fetchall()
        assert reciprocal == 492 and [list(r) for r in audit] == single
    finally:
        db.close()
    assert all((t in ("SIMILAR","SIMI…") and (b,a) in (pairs | short)) == (style=="curve")
               for a,t,b,style in edges)
    return dict(complete=len(pairs), reciprocalPairs=reciprocal, single=single,
                abbreviated=[list(p) for p in sorted(short)])


def parse(xml):
    graph = fromstring(xml)
    rels, nodes = list(graph)[2:]
    positions = {}
    captions = {}
    for node in nodes:
        assert "node" in node.get("class").split() and node[0].get("r") == "25"
        assert float(node[0].get("cx")) == float(node[0].get("cy")) == 0
        x,y = numbers(node.get("transform"))
        key = int(node.attrib["aria-label"].removeprefix("graph-node"))
        positions[x,y] = key
        captions[key] = text(node)
    assert len(positions) == len(captions) == len(nodes) == 120
    edges = [endpoint(e, positions) for e in rels]
    assert len(edges) == len(set((a,b) for a,_,b,_ in edges)) == 1292
    assert not any(a == b for a,_,b,_ in edges)
    totals = Counter(t for _,t,_,_ in edges)
    raw = json.dumps(edges, ensure_ascii=False, separators=(",",":")).encode()
    report = dict(nodes=len(captions), arrows=len(edges), labels=totals,
                  shortNodeLabels=sum(v.endswith("…") for v in captions.values()),
                  shortArrows=sum(n for t,n in totals.items() if t.endswith("…")),
                  styles=Counter(s for *_,s in edges), sequence=sha256(raw).hexdigest(),
                  similarity=summarize(edges))
    return captions, edges, report


def check_inputs(data, captions, edges):
    nodes = list(csv.DictReader(StringIO(data["nodes.csv"])))
    rels = list(csv.DictReader(StringIO(data["relationships.csv"])))
    by_id = {n["nodeId"]:n for n in nodes}
    assert len(by_id) == len(nodes) == 5760
    assert all(e["startNodeId"] in by_id and e["endNodeId"] in by_id for e in rels)
    names = Counter(r["relationshipId"] for r in rels)
    local = {(r["startNodeId"],r["relationshipId"]) for r in rels}
    triples = {(r["startNodeId"],r["relationshipType"],r["endNodeId"]) for r in rels}
    assert len(names)==257 and names["R_000001"]==33
    assert len(local)==len(triples)==len(rels)==6055
    db = sqlite3.connect(":memory:")
    try:
        db.execute("create table rel(a text, b text, k text, r text)")
        db.executemany("insert into rel values(?,?,?,?)",
                       ((r["startNodeId"], r["endNodeId"], r["relationshipType"], r["relationshipId"]) for r in rels))
        assert db.execute("select count(*), count(distinct r), sum(r='R_000001') from rel").fetchone()==(6055,257,33)
        assert db.execute("select count(*) from (select distinct a, r from rel)").fetchone()[0]==6055
        assert db.execute("select count(*) from (select distinct a, b, k from rel)").fetchone()[0]==6055
    finally:
        db.close()
    commands = data["neo4j_import.cypher"].splitlines()[238:252]
    query = " ".join(commands)
    assert all(s in query for s in ("n1.category = n2.category", "n1.nodeId <> n2.nodeId",
               "n1.category IS NOT NULL", "labels(n1) = labels(n2)", "LIMIT 1000", "MERGE (n1)-[:SIMILAR"))
    assert "ORDER BY" not in query.upper() and query.index("LIMIT") < query.index("MERGE")
    # This is a consistency check of the display order, not a stable ID mapping.
    recipes = [r for r in nodes if r["labels"]=="Recipe"]
    sample = recipes[:49]
    for i, r in enumerate(sample,1):
        title = captions[i]
        if title.endswith("…"):
            assert r["name"].startswith(title[:-1])
        else:
            assert r["name"] == title
    seen = {(a,b) for a,rel,b,_ in edges if rel in ("SIMILAR","SIMI…")}
    possible = {(i,j) for i,a in enumerate(sample,1) for j,b in enumerate(sample,1)
                if i != j and a["category"] and a["category"]==b["category"]}
    assert len(possible)==1016 and seen <= possible and len(possible-seen)==16
    assert possible-seen == {(47,j) for j in range(33,47)} | {(48,49),(49,48)}
    choices = Counter(n["category"] for n in recipes if n["category"])
    counts = Counter(n["name"] for n in recipes)
    return dict(nodes=len(nodes), rows=len(rels), graphTypes=Counter(n["labels"] for n in nodes),
                codes=len(names), firstCodeCount=names["R_000001"], localCodes=len(local), triples=len(triples),
                recipes=len(recipes), distinctRecipeNames=len(counts), nonemptyCategories=sum(choices.values()),
                orderedPairsByExactCategory=sum(n*(n-1) for n in choices.values()),
                prefixTrial=dict(count=len(sample), short=sum(captions[i].endswith("…") for i in range(1,50)),
                                 pairs=len(possible), absent=[list(p) for p in sorted(possible-seen)]))


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Use Python with assertions")
    data, metadata = inputs()
    captions, edges, graph = parse(data["9_1_1.svg"])
    stats = check_inputs(data, captions, edges)
    result = dict(commit=PIN, sources=metadata, graph=graph, csv=stats, sqlite=sqlite3.sqlite_version)
    out = HERE.with_suffix(".json")
    if out.exists():
        assert json.loads(out.read_bytes()) == result
    else:
        with out.open("xb") as f:
            f.write((json.dumps(result, indent=2) + "\n").encode())
    print(stats, graph["shortNodeLabels"], graph["shortArrows"])
