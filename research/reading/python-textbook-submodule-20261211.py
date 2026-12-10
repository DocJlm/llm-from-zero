"""Bind the two historical notebooks to the parent's gitlink and replay their local Python examples."""
import ast
from collections import Counter
from contextlib import redirect_stdout
from hashlib import sha1,sha256
from io import StringIO
import json
import math
from pathlib import Path
import re
from urllib.request import Request,urlopen

from bs4 import BeautifulSoup

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
BASE=ROOT/".references/python-v2-textbook-20261211"
PARENT="learn-python-the-smart-way-v2"
CHILD="learn-python-the-smart-way"
OLD="f2eab623fab2ac0b5e20753e9474a8222aa1edff"


def get(path,url):
    if not path.is_file():
        with urlopen(Request(url,headers={"User-Agent":"Book-Reading"}),timeout=40) as r:
            data=r.read()
        path.parent.mkdir(exist_ok=True,parents=True)
        path.write_bytes(data)
    return path.read_bytes()


def blob(raw):
    return sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()


def note_cells(cells,parent):
    mapping=[]
    for i,c in enumerate(cells):
        src="".join(c["source"])
        matches=[j for j,p in enumerate(parent) if (c["cell_type"],src)==(p["cell_type"],"".join(p["source"]))]
        mapping.append(dict(cell=i,kind=c["cell_type"],source_sha256=sha256(src.encode()).hexdigest(),identical_parent_cells=matches))
    return mapping


def run_examples(cells):
    space={}
    rows=[]
    inputs={37:"读者",39:"10",40:"10",42:"1  2"}
    for i,cell in enumerate(cells):
        if cell["cell_type"]!="code" or i in (27,31,49):
            continue
        if i in inputs:
            space["input"]=lambda prompt="":inputs[i]
        stream=StringIO()
        error=None
        try:
            with redirect_stdout(stream):
                exec(compile("".join(cell["source"]),f"notebook-cell-{i}","exec"),space)
        except (SyntaxError,ZeroDivisionError,TypeError,NameError) as e:
            error=type(e).__name__
        expected={33:"SyntaxError",34:"ZeroDivisionError",39:"TypeError",45:"NameError"}.get(i)
        assert error==expected,(i,error)
        rows.append(dict(cell=i,exception=error,stdout_sha256=sha256(stream.getvalue().encode()).hexdigest()))
        if i==35:
            assert stream.getvalue().strip()=="2+2=5"
        if i==40:
            assert "5.0" in stream.getvalue()
        if i==42:
            assert (space["a"],space["b"])==("1","2")
    # Read/execute just the named callback, without requesting a graphical widget.
    callbacks=[]
    for i,args in [(27,(10,20)),(49,(30,))]:
        node,=[n for n in ast.parse("".join(cells[i]["source"])).body if isinstance(n,ast.FunctionDef)]
        exec(compile(ast.Module(body=[node],type_ignores=[]),f"callback-{i}","exec"),space)
        buf=StringIO()
        with redirect_stdout(buf):
            space["f"](*args)
        callbacks.append(dict(cell=i,args=args,output=buf.getvalue().strip()))
    assert "30" in callbacks[0]["output"] and math.isclose(float(callbacks[1]["output"]),.5)
    expr=ast.parse("".join(cells[11]["source"])).body[-1]
    assert isinstance(expr,ast.Expr) and isinstance(expr.value,ast.Constant) and isinstance(expr.value.value,str)
    return dict(plain_script_cells=rows,callbacks=callbacks,cell11_last_node="Expr(Constant(str))")


def review():
    manifest=lambda repo: json.loads((ROOT/"research/manifests"/("datawhalechina--"+repo+".json")).read_bytes())
    parent,current=manifest(PARENT),manifest(CHILD)
    v2=parent["commit"]
    parent_tree=json.loads(get(BASE/"parent.json",f"https://api.github.com/repos/datawhalechina/{PARENT}/git/trees/{v2}"))
    gitlink,=[r for r in parent_tree["tree"] if r["path"]=="textbook"]
    assert (gitlink["type"],gitlink["mode"],gitlink["sha"])==("commit","160000",OLD)
    modules=get(BASE/".gitmodules",f"https://raw.githubusercontent.com/datawhalechina/{PARENT}/{v2}/.gitmodules")
    assert blob(modules)==next(r["blob_sha"] for r in parent["files"] if r["path"]==".gitmodules")
    assert f"url = https://github.com/datawhalechina/{CHILD}" in modules.decode()
    tree=json.loads(get(BASE/"old.json",f"https://api.github.com/repos/datawhalechina/{CHILD}/git/trees/{OLD}?recursive=1"))
    assert not tree["truncated"] and tree["sha"]==OLD
    frozen={r["path"]:r["blob_sha"] for r in current["files"]}
    v2files={r["path"]:r["blob_sha"] for r in parent["files"]}
    records=[]
    notebooks={}
    for r in tree["tree"]:
        if r["type"]!="blob":
            continue
        name=r["path"]
        raw=get(BASE/"source"/name,f"https://raw.githubusercontent.com/datawhalechina/{CHILD}/{OLD}/{name}")
        assert len(raw)==r["size"] and blob(raw)==r["sha"]
        records.append(dict(path=name,blob=r["sha"],bytes=r["size"],sha256=sha256(raw).hexdigest(),
                            same_v2_blobs=[p for p,h in v2files.items() if h==r["sha"]]))
        if not name.endswith(".ipynb"):
            continue
        slide="slides/"+Path(name).name
        corresponding=ROOT/".references/datawhalechina"/PARENT/slide
        assert blob(corresponding.read_bytes())==v2files[slide]
        cells=json.loads(raw)["cells"]
        parent_cells=json.loads(corresponding.read_bytes())["cells"]
        mapping=note_cells(cells,parent_cells)
        notebooks[name]=dict(parent_slide=slide,parent_blob=v2files[slide],parent_cells=len(parent_cells),
                             cells=mapping,types=dict(Counter(r["cell_type"] for r in cells)),
                             exact_source_matches=sum(bool(r["identical_parent_cells"]) for r in mapping))
        if len(cells)==52:
            notebooks[name]["cpu"]=run_examples(cells)
    assert len(records)==19 and len(notebooks)==2
    assert not set(frozen).intersection(r["path"] for r in records)
    html=get(BASE/"P1000.html","https://www.luogu.com.cn/problem/P1000")
    context=json.loads(BeautifulSoup(html,"html.parser").find(id="lentille-context").string)
    content=context["data"]["problem"]["content"]
    body=re.search(r"```plain[^\S\n]*\n([\s\S]*?)\n```",content["description"])[1]
    assert content["formatI"]=="无" and content["formatO"]=="如描述。"
    stream=StringIO()
    for line in body.splitlines():
        print(line,file=stream)
    assert stream.getvalue()==body+"\n"
    return dict(parent=parent["repository"],parent_revision=v2,gitmodules_blob=blob(modules),submodule=CHILD,gitlink=gitlink,
                separately_frozen_v1=current["commit"],separately_frozen_v1_files=len(frozen),files=records,notebooks=notebooks,
                p1000=dict(url="https://www.luogu.com.cn/problem/P1000",html_sha256=sha256(html).hexdigest(),
                           content_sha256=sha256(body.encode()).hexdigest(),lines=len(body.splitlines()),
                           widths=list(map(len,body.splitlines())),bytes_without_final_lf=len(body.encode()),
                           local_output_sha256=sha256(stream.getvalue().encode()).hexdigest(),submitted=False))


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions.")
    report=review()
    manifest={key:report.pop(key) for key in ("parent","parent_revision","gitmodules_blob","submodule","gitlink",
                                               "separately_frozen_v1","separately_frozen_v1_files","files")}
    manifest["license_scope"]="No standalone license file in this historical child tree. No upstream notebook or illustration redistributed."
    file=ROOT/"research/manifests/python-textbook-submodule-20261211.json"
    file.write_bytes((json.dumps(manifest,ensure_ascii=False,indent=2)+"\n").encode())
    report["manifest_sha256"]=sha256(file.read_bytes()).hexdigest()
    Path(__file__).with_suffix(".json").write_bytes((json.dumps(report,ensure_ascii=False,indent=2)+"\n").encode())
    print([(n,len(v["cells"]),v["exact_source_matches"]) for n,v in report["notebooks"].items()],report["p1000"]["lines"])
