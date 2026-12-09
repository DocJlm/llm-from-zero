"""Read-only checks on fixed tutorial snippets plus a small independent state simulation."""
from hashlib import sha256
import json
from easy_vibe_locales import verify,save


def inspect(lines,rows,widgets,fences):
    assert len(rows)==480 and len(widgets)==7 and len(fences)==32
    headings=[]
    blocks=[]
    inside=False
    for i,text in rows:
        if text.startswith(chr(96)*3):
            inside=not inside
        elif not inside and text.startswith("## "):
            headings.append(i)
    assert len(headings)==11 and not inside
    objects=[]
    for (start,kind),(end,closing) in zip(fences[::2],fences[1::2],strict=True):
        assert not closing and kind in ("","json","java")
        src="\n".join(lines[start:end-1])+"\n"
        block=dict(start=start,end=end,kind=kind,sha256=sha256(src.encode()).hexdigest())
        if kind=="json":
            try:
                obj=json.loads(src)
            except json.JSONDecodeError as err:
                block.update(result="illustration",first_error=start+err.lineno)
                assert src.lstrip().startswith("//")
                assert "HTTP/1.1 " in src or "{ ... }" in src
            else:
                objects.append(obj)
                block.update(result="object",keys=sorted(obj))
        blocks.append(block)
    assert sum(b["kind"]=="json" for b in blocks)==11 and len(objects)==6
    assert sum(b["kind"]=="java" for b in blocks)==1
    exhausted,declined,article,repo,error,tweet=objects
    assert exhausted["error"]["code"]==429 and exhausted["error"]["status"]=="RESOURCE_EXHAUSTED"
    assert exhausted["error"]["details"][0]["reason"]=="RESOURCE_AVAILABILITY"
    assert declined["error"]["code"]=="card_declined"
    author=article["data"]["relationships"]["author"]["data"]
    matching=[u for u in article["included"] if {k:u[k] for k in ("type","id")}==author]
    assert len(matching)==1 and matching[0]["attributes"]["name"]
    assert "html_url" in repo and "url" not in repo and "documentation_url" in error
    assert "author_id" not in tweet["data"] and len(tweet["includes"]["users"])==1
    accept,=[i for i,t in rows if "Accept: vnd.api.v2+json" in t]
    return dict(headings=headings,accept_line=accept,blocks=blocks,author_match_count=len(matching))


def simulate():
    # In-memory, single-threaded lesson. No network and no persistence.
    present=True
    deletes=[]
    for _ in range(2):
        status=204 if present else 404
        present=False
        deletes.append(dict(response=status,present=present))
    assert deletes==[dict(response=204,present=False),dict(response=404,present=False)]
    updates={}
    for name,change in [("set",lambda old:5),("increment",lambda old:old+2)]:
        value=3
        updates[name]=[value]
        for _ in range(2):
            value=change(value)
            updates[name].append(value)
    assert updates==dict(set=[3,5,5],increment=[3,5,7])

    # Trace ID changes on each attempt. A logical creation keeps its operation key.
    seen={}
    receipts=[]
    for trace,reader,key,chapter in [
        ("r1","a","op1",1306),("r2","a","op1",1306),
        ("r3","a","op1",1503),("r4","b","op1",1306),("r5","a","op2",1306)
    ]:
        identity=(reader,key)
        if identity not in seen:
            seen[identity]=(chapter,len(seen)+1)
            outcome="created"
        elif seen[identity][0]==chapter:
            outcome="replayed"
        else:
            outcome="conflict"
        receipts.append(dict(trace=trace,reader=reader,key=key,chapter=chapter,result=outcome,
                             item=seen[identity][1] if outcome!="conflict" else None,count=len(seen)))
    assert [r["item"] for r in receipts]==[1,1,None,2,3]
    assert [r["count"] for r in receipts]==[1,1,1,2,3]
    assert seen[("a","op1")]==(1306,1)
    return dict(delete=deletes,patch=updates,create=receipts)


if __name__=="__main__":
    assert __debug__
    result=verify(__file__,"easy-vibe-root-12.jsonl",1,"appendix/4-server-and-backend/api-design.md",
                  ["en","de-de","es-es","fr-fr","ja-jp","ko-kr","ar-sa","vi-vn"],inspect)
    blocks=[b for doc in result["editions"].values() for b in doc["blocks"]]
    result.update(blocks=len(blocks),parsed=sum(b.get("result")=="object" for b in blocks),
                  illustrations=sum(b.get("result")=="illustration" for b in blocks),simulation=simulate(),
                  scope="按非空行顺序去重，保留原行号。只解析原文标注 json 的围栏。增删改行为用单进程内存演算，未调用服务、验证并发或实测持久恢复。")
    save(__file__,result)
