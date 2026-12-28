"""Test whether identical visible path summaries have the same underlying evidence."""
from collections import Counter
from hashlib import sha1, sha256
from importlib import import_module
from pathlib import Path
import json
import sqlite3

SELF=Path(__file__).resolve()
ROOT=SELF.parents[2]
old=import_module('rag-arrows-20261227')
inputs=[(old.IMAGE,'核 120 个可见节点名及两类步骤关系，另按几何条件逐边核端点。未逐字读路径坐标，未推断被省略的原名。',
         '四个节点都叫步骤1。26 连到 3446，3446 连到 3447。若中途跳到同名的 3579，再到 3580，三项可见文字与上一条连续路径相同。'),
        ('docs/chapter9/01_graph_rag_architecture.md','重看开头的章题、插图、项目背景和 1.1–1.2，止于环境配置之前。',
         '上章按父子块取候选，本章引入路径来表达多次关联。展示的箭头足以练习检查中间节点，无法单凭导出图比较两种检索的准确率。'),
        ('code/C9/rag_modules/graph_data_preparation.py','复读 179–275 行，从构造菜谱文档到依次填入步骤。没有运行数据库或脚本。',
         '循环从当前记录取 node_id，步骤查询从这个编号的节点出发，另用步骤顺序排序。按同名步骤接下一条边是本次构造的反例，不是该函数的实现。')]


def records():
    fixed=json.loads((ROOT/'research/manifests/datawhalechina--all-in-rag.json').read_bytes())
    assert fixed['commit']==old.PIN
    entries={f['path']:f for f in fixed['files']}
    rows=[]
    for key,scope,note in inputs:
        src=ROOT/'.references'/fixed['repository']/key
        body=src.read_bytes()
        meta=entries[key]
        assert len(body)==meta['bytes'] and sha256(body).hexdigest()==meta['sha256']
        assert sha1(b'blob '+str(len(body)).encode()+b'\0'+body).hexdigest()==meta['blob_sha']
        rows.append(dict(repository=fixed['repository'],commit=old.PIN,path=key,
                         **{k:meta[k] for k in ('blob_sha','bytes','sha256')},read_date='2026-12-28',
                         status='partial',read_scope=scope,observation=note,
                         execution='仅用本书程序核图与复算两步连接。未执行上游代码。'))
    return rows,(ROOT/'.references'/fixed['repository']/old.IMAGE).read_bytes()


def query(db,mode):
    assert mode in ('id','caption')
    # Retain both IDs and compare a join on the visible text with a join on identity.
    return list(db.execute("""
      SELECT e.src,e.dst,f.src,f.dst
      FROM edges e JOIN nodes a ON a.id=e.dst
      JOIN nodes b ON CASE WHEN :same THEN a.id=b.id ELSE a.caption=b.caption END
      JOIN edges f ON f.src=b.id
      WHERE e.label='CONTAINS_STEP' AND f.label='NEXT_STEP'
      ORDER BY 1,2,3,4
    """,{'same':int(mode=='id')}))


def main():
    rows,xml=records()
    names,edges,proof=old.parse(xml)
    assert proof==json.loads(old.HERE.with_suffix('.json').read_bytes())['graph']
    first=[(x,y) for x,s,y,_ in edges if s=='CONTAINS_STEP']
    second=[(x,y) for x,s,y,_ in edges if s=='NEXT_STEP']
    assert len(first)==28 and len(second)==22
    assert all('…' not in names[i] for group in (first,second) for pair in group for i in pair)
    paths=sorted((a,b,c,d) for a,b in first for c,d in second if names[b]==names[c])
    good=[row for row in paths if row[1]==row[2]]
    bad=[row for row in paths if row[1]!=row[2]]
    assert (len(paths),len(good),len(bad))==(61,21,40)
    db=sqlite3.connect(':memory:')
    try:
        db.executescript('CREATE TABLE edges(src INTEGER,label TEXT,dst INTEGER);'
                         'CREATE TABLE nodes(id INTEGER PRIMARY KEY,caption TEXT);')
        db.executemany('INSERT INTO nodes VALUES(?,?)',names.items())
        db.executemany('INSERT INTO edges VALUES(?,?,?)',[(a,t,b) for a,t,b,_ in reversed(edges)])
        assert query(db,'id')==good and query(db,'caption')==paths
        count=db.execute("""
          SELECT COUNT(*) FROM (
            SELECT DISTINCT src.caption,a.caption,dst.caption FROM edges e
            JOIN nodes src ON src.id=e.src JOIN nodes a ON a.id=e.dst
            JOIN nodes b ON b.caption=a.caption JOIN edges f ON f.src=b.id
            JOIN nodes dst ON dst.id=f.dst
            WHERE e.label='CONTAINS_STEP' AND f.label='NEXT_STEP')
        """).fetchone()[0]
    finally:
        db.close()
    def shown(p):
        return names[p[0]],names[p[1]],names[p[3]]
    valid=set(map(shown,good))
    invalid=Counter(map(shown,bad))
    assert len(valid)==21 and len(invalid)==15 and len(valid&invalid.keys())==13
    assert len(valid|invalid.keys())==count==23
    assert (26,3446,3446,3447) in good and (26,3446,3579,3580) in bad
    assert shown((26,3446,3446,3447))==shown((26,3446,3579,3580))
    assert sum(invalid[k] for k in valid)==34
    assert sorted(v for k,v in invalid.items() if k not in valid)==[3,3]
    # All four step-1 IDs occur at the end of a first edge and start of a second.
    starts={i for i,t in names.items() if t=='步骤1'}
    assert len(starts)==4 and starts<={j for _,j in first}&{j for j,_ in second}
    by_step=Counter(int(names[b].removeprefix('步骤')) for _,b,_,_ in bad)
    assert by_step=={1:12,2:12,3:7,4:9}
    result=dict(program=sha256(SELF.read_bytes()).hexdigest(),arrows=proof['sequence'],
                image=rows[0]['sha256'],pairs=sha256(json.dumps(paths).encode()).hexdigest(),
                acceptedRelations=[len(first),len(second)],byId=len(good),byCaption=len(paths),
                broken=len(bad),brokenByStep=sorted(by_step.items()),distinctCaptions=count,
                both=len(valid&invalid.keys()),brokenWithValidCaption=sum(invalid[k] for k in valid),
                onlyBroken=len(invalid.keys()-valid),sqliteMatches=True)
    files={'.json':json.dumps(result,indent=2,ensure_ascii=False)+'\n',
           '.jsonl':''.join(json.dumps(r,ensure_ascii=False,separators=(',',':'))+'\n' for r in rows)}
    for suffix,content in files.items():
        path=SELF.with_suffix(suffix)
        if path.is_file():assert path.read_bytes()==content.encode()
        else:path.write_bytes(content.encode())
    print(result)


if __name__=='__main__':
    if not __debug__:raise ValueError('enable assertions')
    main()
