"""Reconcile the public Vijos problem links with the locally pinned Python worksheet."""
import ast
from contextlib import redirect_stdout
import decimal
import io
import math
import platform
from pathlib import Path
import hashlib,json
from html.parser import HTMLParser
ROOT=Path(__file__).resolve().parents[2]
DIR=ROOT/".references/python-vijos-20261211"

class Body(HTMLParser):
    def __init__(self):
        super().__init__()
        self.depth=0
        self.parts=[]
        self.images=[]
        self.refs=[]
        self.found=0

    def handle_starttag(self,tag,attrs):
        attr=dict(attrs)
        if tag=="div":
            if not self.depth and "problem-content" in attr.get("class","").split():
                self.depth=1
                self.found+=1
            elif self.depth:
                self.depth+=1
        if tag=="a" and attr.get("href","").startswith("/d/datawhale_p2s/"):
            self.refs.append(attr["href"])
        if not self.depth:return
        if tag in ("p","br","pre","h1","h2","li","h3","div"):self.parts.append("\n")
        if tag=="img":self.images.append(attr["src"])
        if tag=="a":self.parts.append(attr.get("href",""))

    def handle_data(self,data):
        if self.depth:self.parts.append(data)

    def handle_endtag(self,tag):
        if tag=="div" and self.depth:self.depth-=1

    def statement(self):
        return "\n".join(s.strip() for s in "".join(self.parts).splitlines() if s.strip())


def parse(stem):
    parser=Body()
    parser.feed((DIR/(stem+".html")).read_text("utf8"))
    parser.close()
    return parser

COURSE=ROOT/".references/datawhalechina/learn-python-the-smart-way-v2"
HOMEWORK=COURSE/"homework/hw1.py"
SHA="8623a0f8d3dedaf6bf7705a3ac19bf87d3b181a9292dde18e74f616a2a214276"
INDEX=Path(__file__).parents[1]/"manifests/python-vijos-20261211.json"
VERSION="9c683d7209e03a55fe6fba55a713c4cbfbd855f3"
URL="https://vijos.org/d/datawhale_p2s/"
H={"test":"633ebeabf41362b872fe7dfd","hw1":"633ede07f41362b872fe7ec7"}
NAMES=["distance","circlesIntersect","getInRange","eggCartons","pascalsTriangleValue","getKthDigit",
       "setKthDigit","nearestOdd","numberOfPoolBalls","numberOfPoolBallRows","colorBlender"]


def dump(path,data):
    path.write_bytes((json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False)+"\n").encode())


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def public_pages():
    def paths(key):
        return sorted(set(parse(key).refs))
    tasks=[s for s in paths("homework") if s.startswith("/d/datawhale_p2s/homework/")]
    assert {s.split("/")[-1] for s in tasks}==set(H.values())
    problems=[s for s in paths("p") if s.startswith("/d/datawhale_p2s/p/") and s.split("/")[-1].isdecimal()]
    assert [int(p.split("/")[-1]) for p in problems]==[1002,*range(1004,1016)]
    requested={"homework":"homework","p":"p"}
    for name,hw in H.items():
        prefix="homework/"+hw
        requested[hw]=prefix
        paths_for_hw=[s.split("/")[-1] for s in paths(hw) if s.startswith("/d/datawhale_p2s/"+prefix+"/")]
        assert paths_for_hw==(["1001"] if name=="test" else ["1002"])
        requested["task-"+paths_for_hw[0]]=prefix+"/"+paths_for_hw[0]
    for url in problems:
        number=url.split("/")[-1]
        requested["p"+number]="p/"+number
    receipts=[]
    texts={}
    for key,suffix in requested.items():
        meta=json.loads((DIR/(key+".json")).read_bytes())
        raw=(DIR/(key+".html")).read_bytes()
        assert meta["url"]==meta["final"]==URL+suffix and meta["status"]==200
        assert sha(raw)==meta["sha256"] and len(raw)==meta["size"]
        receipt=dict(file=key+".html",**meta)
        if key.startswith("task-") or (key.startswith("p") and key!="p"):
            view=parse(key)
            assert view.found==1 and view.depth==0 and not view.images
            texts[key]=view.statement()
            receipt.update(statement_sha256=sha(texts[key].encode()),characters=len(texts[key]))
        receipts.append(receipt)
    assert len(texts)==15
    assert texts["task-1002"].splitlines()[2:]==texts["p1002"].splitlines()[1:]==texts["p1005"].splitlines()[1:]
    for i,name in enumerate(NAMES,1005):
        assert name+"(" in texts["p"+str(i)]
    return receipts


def addition():
    from zipfile import ZipFile
    raw=DIR/"test-data.zip"
    meta=json.loads(raw.with_suffix(".json").read_bytes())
    assert sha(raw.read_bytes())==meta["sha256"]=="09586d62784c044ff33e83ceb445f92177d0323a18323ab3bfe206fad626f1ca"
    assert meta["url"] in parse("task-1001").statement()
    with ZipFile(raw) as data:
        info=[f for f in data.infolist() if not f.is_dir()]
        assert len(info)==30 and data.testzip() is None
        cases=[]
        def case(inp,out):
            x,y=map(int,data.read(inp).split())
            expected=int(data.read(out))
            assert 0<=x<=32767 and 0<=y<=32767 and x+y==expected
            return dict(input=inp,output=out,correct=True)
        cases.append(case("SampleInput.txt","SampleOutput.txt"))
        lines=[v for v in data.read("Config.ini").decode("ascii").splitlines() if v]
        assert int(lines[0])==len(lines[1:])==10
        for i,line in enumerate(lines[1:]):
            inp,out,*rest=line.split("|")
            assert [inp,out]==[f"input{i}.txt",f"output{i}.txt"]
            cases.append(case("Input/"+inp,"Output/"+out))
        return dict(**meta,members={f.filename:sha(data.read(f)) for f in info},cases=cases)


def worksheet():
    raw=HOMEWORK.read_bytes()
    if sha(raw)!=SHA:
        raise RuntimeError("Review the new source first")
    # Only definitions of this reviewed snapshot. No import of the linter, startup or bonus calls.
    tree=ast.parse(raw)
    defs=[fn for fn in tree.body if isinstance(fn,ast.FunctionDef) and fn.name!="main"]
    sandbox={"math":math,"decimal":decimal}
    exec(compile(ast.Module(body=defs,type_ignores=[]),str(HOMEWORK),"exec"),sandbox)
    enabled={s.value.func.id for s in next(fn for fn in defs if fn.name=="testAll").body
             if isinstance(s,ast.Expr) and isinstance(s.value,ast.Call)}
    summary=[]
    with redirect_stdout(io.StringIO()):
        sandbox["testAll"]()
        for i,name in enumerate(NAMES,1005):
            test="test"+name[0].upper()+name[1:]
            group=next(fn for fn in defs if fn.name==test)
            cases=[s for s in group.body if isinstance(s,ast.Assert)]
            failed=[]
            for statement in cases:
                try:
                    exec(compile(ast.Module(body=[statement],type_ignores=[]),str(HOMEWORK),"exec"),sandbox)
                except AssertionError:
                    failed.append(statement.lineno)
            summary.append(dict(number=i,name=name,definitions=[fn.lineno for fn in defs if fn.name==name],
                                enabled=test in enabled,assertions=len(cases),failed_lines=failed))
    assert {r["number"] for r in summary if not r["enabled"]}=={1011,1012,1015}
    assert all((not row["failed_lines"])==row["enabled"] for row in summary)
    boundary=[]
    def compare(case,name,args,reference):
        try:
            got=sandbox[name](*args)
        except TypeError:
            got="TypeError"
        boundary.append(dict(case=case,name=name,args=args,actual=got,reference=reference))
    n=12*2**53+1
    compare("integer packing","eggCartons",[n],(n+11)//12)
    compare("string input","pascalsTriangleValue",["3",1],None)
    compare("fractional input","pascalsTriangleValue",[3.0,1],None)
    compare("large coefficient control","pascalsTriangleValue",[60,30],math.comb(60,30))
    compare("next row","pascalsTriangleValue",[61,30],math.comb(61,30))
    rows=2**28
    compare("one after a triangular number","numberOfPoolBallRows",[rows*(rows+1)//2+1],rows+1)
    compare("strict containment under worksheet convention","circlesIntersect",[0,0,5,0,0,1],True)
    assert [i for i,r in enumerate(boundary) if r["actual"]!=r["reference"]]==[0,1,2,4,5]
    return dict(groups=summary,boundaries=boundary)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    pages=public_pages()
    report=worksheet()
    files=["LICENSE","homework/hw1.py","docs/Schedule/schedule.md","docs/Contribute/contribute_detail/homework.md"]
    dump(INDEX,dict(upstream="datawhalechina/learn-python-the-smart-way-v2",commit=VERSION,
                    files={f:sha((COURSE/f).read_bytes()) for f in files},cache=DIR.name,pages=pages,addition=addition()))
    dump(Path(__file__).with_suffix(".json"),dict(python=platform.python_version(),source=SHA,
        manifest=sha(INDEX.read_bytes()),**report))
    print(len(pages),len(report["groups"]),sum(r["assertions"] for r in report["groups"] if r["enabled"]))
    print([(r["number"],r["assertions"],len(r["failed_lines"])) for r in report["groups"]])
    print(report["boundaries"])
