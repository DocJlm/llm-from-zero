"""Measure all rendered disclosure fragments, then open the actual affected pages."""
from importlib import import_module
from pathlib import Path
import json
import sys

from part17_reader_zip import ROOT,HERE,digest,read,write

NAME="record-weights"
CAT=ROOT/"docs/.vitepress/theme/data/catalog.json"


def verify(cli,port,mode,dist):
    base=f"http://127.0.0.1:{port}/llm-from-zero/zh-cn/"
    pages=[r["slug"] for r in read(CAT) if r["kind"] in ("course","model","paper","lab")]
    work=ROOT/"tmp"/(NAME+"-"+mode+"-reader")
    work.mkdir(exist_ok=True)
    def check(kind,**kwargs):
        src=HERE/(NAME+"-"+kind+".js")
        script=work/src.name
        config=json.dumps(dict(base=base,**kwargs))
        script.write_text(src.read_text(encoding="utf8").replace("__CONFIG__",config),encoding="utf8")
        data=import_module("kimi-sparse").exercise(cli,script)
        return dict(data,checker=digest(src))

    baseline=read(HERE/(NAME+"-layout-before.json"))
    old=read(HERE/(NAME+"-spot-before.json"))
    assert old["commit"]=="0d55f30da37f51557a71447b6d624f74d444b307"
    paragraphs=read(HERE/(NAME+"-math-before.json"))
    assert baseline["css"].replace(".vp-doc details :not(", ".vp-doc :not(")==paragraphs["css"]
    assert paragraphs["css"] in (ROOT/"docs/.vitepress/theme/style.css").read_text(encoding="utf8")
    layout=check("layout",ids=pages,css="")
    assert layout["rows"]==baseline["rows"] and [row[0] for row in layout["rows"]]==pages
    assert layout["view"]==baseline["view"]==320 and layout["content"]==baseline["content"]==272
    assert layout["checker"]==baseline["checker"]
    initial,trial=baseline["totals"]
    expected=sum((dist/"zh-cn"/(slug+".html")).read_text(encoding="utf8").split("<main ",1)[1].split("</main>",1)[0].count("<details") for slug in pages)
    assert expected==sum(q[1] for q in layout["rows"])==3044
    assert layout["totals"]==[trial]==[dict(count=expected,bad=[],largest=0)]
    inline=check("math",ids=pages,css="")
    assert inline["checker"]==paragraphs["checker"] and inline["content"]==272
    assert [row[0] for row in inline["rows"]]==pages and inline["view"]==320
    assert len(paragraphs["totals"][0]["bad"])==24 and not paragraphs["totals"][1]["bad"]
    count=sum(row[1] for row in inline["rows"])
    assert count>=6818 and inline["totals"]==[dict(count=count,bad=[],largest=0)]
    places=[r[:2] for r in initial["bad"]]
    assert len(places)==len(old["rows"])==24
    current=check("spot",places=places)
    assert current["checker"]==old["script"]
    assert len(current["rows"])==len(places)
    for key,prior,now in zip(places,old["rows"],current["rows"],strict=True):
        assert [now["slug"],now["index"]]==[prior["slug"],prior["index"]]==key
        assert now["title"]==prior["title"] and prior["measurements"][-1]["outer"]>1
        assert [item["size"] for item in now["measurements"]]==[16,19,22]
        for item in now["measurements"]:
            assert item["page"]==320 and item["outer"]<=1, (key,item)
            assert all(x=="0px" for x in item["code"]), (key,item)
            assert all(abs(total-visible-left)<=1 for visible,total,left in item["math"]), (key,item)
    assert sum(c["measurements"][-1]["page"]>320 for c in old["rows"])==10
    assert any(i["math"] for v in current["rows"] for i in v["measurements"])
    report=dict(checker=digest(Path(__file__)),catalog=digest(CAT),source=digest(HERE/(NAME+"-layout-before.json")),
                before=digest(HERE/(NAME+"-spot-before.json")),layout=layout,live=current,
                math_before=digest(HERE/(NAME+"-math-before.json")),inline=inline)
    if mode=="staged":
        assert report==read(HERE/(NAME+"-ordinary-width.json"))
    write(HERE/(NAME+"-"+mode+"-width.json"),report)
    print(mode,len(pages),expected,len(places),max(r["measurements"][-1]["outer"] for r in current["rows"]),flush=True)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable checks")
    book=import_module("record-weights")
    verify(sys.argv[1],book.ORDINARY_PORT,"ordinary",book.NORMAL)
