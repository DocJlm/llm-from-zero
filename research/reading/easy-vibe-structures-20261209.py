"""Recheck a few teaching claims with finite examples. No component execution or timing."""
from collections import deque,Counter
from itertools import permutations
from pathlib import Path
import hashlib
import json
import re

ROOT=Path(__file__).resolve().parents[2]


def source_rows():
    notes=Path(__file__).with_suffix(".jsonl")
    rows=[]
    for text in notes.read_text("utf8").splitlines():
        r=json.loads(text)
        raw=(ROOT/".references/datawhalechina/easy-vibe"/r["path"]).read_bytes()
        digest=hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()
        assert digest==r["blob_sha"] and len(raw)==r["bytes"]
        lines=raw.decode("utf8").splitlines()
        sections=[n for n,s in enumerate(lines,1) if re.match(r"## [1-7]\.",s)]
        widgets=[n for n,s in enumerate(lines,1) if s.startswith("<")]
        bfs=[n for n,s in enumerate(lines,1) if "BFS" in s]
        short=r["adaptation"]=="abridged"
        assert len(sections)==7 and len(widgets)==(6 if short else 7) and bool(bfs)!=short
        rows.append(dict(path=r["path"],blob=digest,lines=len(lines),section_lines=sections,
                         component_lines=widgets,bfs_lines=bfs))
    assert len(rows)==6
    return rows


def search(order,target):
    children={}
    for key in order:
        node=order[0]
        while node in children:
            slot=int(key>node)
            if children[node][slot] is None:
                children[node][slot]=key
                break
            node=children[node][slot]
        children[key]=[None,None]
    path=[]
    node=order[0]
    while node is not None:
        path.append(node)
        if node==target:
            return path
        node=children[node][int(target>node)]
    raise AssertionError(target)


def insert_after(size,position):
    # Linked list with node IDs 0..size-1. Locate the predecessor by walking from the head.
    successor=list(range(1,size))+[None]
    prev,steps=0,0
    for _ in range(position):
        prev=successor[prev]
        steps+=1
    successor.append(successor[prev])
    successor[prev]=size
    assert successor[prev]==size and successor[size]==position+1
    return dict(length=size,zero_based_predecessor=position,walk=steps,link_assignments=2)


def probes():
    table=[None]*16
    trace=[]
    for key in (3,19,35,51,67):
        slot=key%len(table)
        seen=[slot]
        while table[slot] is not None:
            slot=(slot+1)%len(table)
            seen.append(slot)
        table[slot]=key
        trace.append([key,seen])
    assert trace[-1]==[67,[3,4,5,6,7]]
    return trace


def routes():
    graph={"A":{"C":10,"B":1},"B":{"A":1,"C":1},"C":{"A":10,"B":1}}
    queue=deque([("A",0)])
    found={"A"}
    while queue:
        path,cost=queue.popleft()
        if path[-1]=="C":
            break
        for city,d in graph[path[-1]].items():
            if city not in found:
                found.add(city)
                queue.append((path+city,cost+d))
    best=min((sum(graph[a][b] for a,b in zip(p,p[1:])),p) for p in ("AC","ABC"))
    assert (path,cost)==("AC",10) and best==(2,"ABC")
    return dict(edges=graph,bfs=dict(path=path,distance=cost),shortest=dict(path=best[1],distance=best[0]))


if __name__=="__main__":
    assert __debug__
    histogram=Counter(max(len(search(order,x)) for x in order) for order in permutations(range(1,6)))
    assert histogram=={3:40,4:64,5:16}
    assert search([1,2,3,4,5],5)==[1,2,3,4,5] and search([3,2,4,1,5],5)==[3,4,5]
    report=dict(scope="六份译文的文件与节次复查。五键穷举记录根到最深节点的节点数，链表单列定位成本，线性探测使用固定取余。只比较三点图上的跳数和路程。没有运行上游组件或计时。",
                sources=source_rows(),max_nodes_in_search=histogram,
                linked=[insert_after(n,n//2) for n in [8,16,32]],linear_probing=probes(),routes=routes(),
                external_scope="普林斯顿 Algorithms 4e 页面搜索摘录，限非平衡树、按边数求最短路与线性探测的散列假设，未作通读登记。",
                references=["https://algs4.cs.princeton.edu/code/edu/princeton/cs/algs4/BST.java.html","https://algs4.cs.princeton.edu/code/javadoc/edu/princeton/cs/algs4/BreadthFirstPaths.html","https://algs4.cs.princeton.edu/code/edu/princeton/cs/algs4/LinearProbingHashST.java.html"])
    Path(__file__).with_suffix(".json").write_bytes((json.dumps(report,ensure_ascii=False,indent=2)+"\n").encode())
    print(histogram,report["linked"],report["routes"])
