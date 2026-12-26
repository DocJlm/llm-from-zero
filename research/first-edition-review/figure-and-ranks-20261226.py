"""Check two printed scales and all permitted integer constants using the shipped RRF."""
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile
from fractions import Fraction as Q
from hashlib import sha256
import json
import re
import subprocess
import sys

from part17_reader_zip import ROOT, HERE, read, write, digest

SELF = Path(__file__).resolve()
BOOK = ROOT/"docs/zh-cn/course"
CHAPTERS = ["12-training-systems/compute-and-bandwidth", "15-applications/lexical-retrieval",
            "15-applications/fusion-and-reranking", "15-applications/retrieval-answer-evaluation"]
LAB = "labs/90-fusion-reranking/retrieval.py"
ZIP = "labs/application-retrieval/application-retrieval.zip"
PAPER = "https://www.eng.auburn.edu/~vagrawal/COURSE/READING/ARCH/roofline%20An%20insightful%20performance%20model%20for%20Multicore.pdf"
RRF = "https://cormack.uwaterloo.ca/cormacksigir09-rrf.pdf"
TOC = "https://assets.cambridge.org/97805218/65715/toc/9780521865715_toc.pdf"


def linked():
    papers = read(HERE/"repository-targets-20261226.json")["external"]
    sections = read(HERE/"reader-links-evidence.json")["unconfirmed"][3:]
    rows = []
    for stem, field in [('application-sparse-iir-basics-ledger','units'),
                        ('application-rag-eval-source-ledger','records')]:
        ledger = HERE.parent/"reading"/(stem+".json")
        for row in read(ledger)[field]:
            if row.get("url") not in sections:
                continue
            path = ROOT/row["path"]
            assert digest(path) == row["sha256"] and path.stat().st_size == row["bytes"]
            raw = path.read_text("latin1")
            title = re.search(r"<TITLE>(.*?)</TITLE>",raw,re.I|re.S)[1].strip()
            up = re.search(r'<LINK REL="up" HREF="([^"]+)">',raw,re.I)[1]
            rows.append(dict(url=row["url"],sha256=row["sha256"],title=title,parent=up,
                             ledger=ledger.name))
    assert sorted(x["url"] for x in rows)==sorted(sections)
    assert {x["title"]:x["parent"] for x in rows if x["title"] in ("Tokenization","Tf-idf weighting")} == {
        "Tokenization":"determining-the-vocabulary-of-terms-1.html",
        "Tf-idf weighting":"term-frequency-and-weighting-1.html"}
    toc = ROOT/".references/ir-publication-20261226/9780521865715_toc.pdf"
    assert digest(toc)=="b949920824a6b3e91fc49a61dca90f42a7f8cfaab7e33435a0b1576029846995"
    selection = {1:{"1.2":6,"2.2":21},2:{"6.2":107,"8.4":145}}
    for page, entries in selection.items():
        contents=subprocess.check_output(["pdftotext","-enc","UTF-8","-layout","-f",str(page),"-l",str(page),
                                          str(toc),"-"]).decode("utf8")
        for key,target in entries.items():
            assert re.search(r"^\s*"+re.escape(key)+r"\s+.+\s+"+str(target)+r"\s*$",contents,re.M)
    texts=[(BOOK/(k+".md")).read_text("utf8") for k in CHAPTERS]
    assert all(url in text for url,text in zip([PAPER,TOC,RRF,TOC+"#page=2"],texts,strict=True))
    assert all(any(url in text for text in texts) for url in sections)
    assert papers["author"]["equal"] and papers["author"]["url"]==RRF
    assert any(r['url']==PAPER and r.get('equal') for r in papers['secondary'])
    return dict(links=rows,contents=selection,toc=TOC,toc_sha256=digest(toc),
                roofline=PAPER,rrf=RRF,previous=digest(HERE/"repository-targets-20261226.json"))


def roofline():
    peak,bandwidth=Q("17.6"),Q(15)
    ridge=peak/bandwidth
    assert ridge==Q(88,75) and round(float(ridge),2)==1.17
    ceilings=[min(peak,bandwidth*i) for i in (1,2)]
    assert ceilings==[Q(15),peak] and Q(16,15)!=ridge
    return dict(printed_pages=[66,67,68,75],figure_1a_estimated_knee=1,peak=str(peak),bandwidth=str(bandwidth),
                ridge=str(ridge),intensities=[1,2],ceilings=list(map(str,ceilings)))


SWEEP = """
from collections import Counter
from fractions import Fraction as F
from retrieval import fuse, Rejected
import json
routes={"lexical":["T01","T02","T03"],"dense":["T05","T03","T01"]}
orders=Counter()
examples=[]
for c in range(10001):
    rows=fuse(routes,c)
    actual={r['doc_id']:F(r['fraction']) for r in rows}
    a,b,d=[F(1,c+i) for i in (1,2,3)]
    assert actual=={'T01':a+d,'T03':b+d,'T05':a,'T02':b}
    gap=actual["T03"]-actual["T05"]
    assert gap==F(c*c+2*c-1,(c+1)*(c+2)*(c+3))
    order=','.join(actual)
    expected='T01,T05,T03,T02' if c==0 else 'T01,T03,T05,T02'
    assert order==expected
    orders[order]+=1
    if c in (0,1,60,10000):
        examples.append(dict(c=c,gap=str(gap),order=order))
bad=[-1,10001,True,0.4142]
for c in bad:
    try:
        fuse(routes,c)
    except Rejected as e:
        assert e.code=="invalid_constant"
    else:
        raise AssertionError(c)
print(json.dumps(dict(orders=orders,checked=sum(orders.values()),examples=examples,rejected=bad)))
"""


def ranks():
    chapter=(BOOK/(CHAPTERS[2]+".md")).read_text("utf8")
    snippet,=[s for s in re.findall(r'(?ms)^\x60{3}python\n(.*?)^\x60{3}$',chapter) if s.startswith('from retrieval import fuse')]
    archive=ROOT/'docs/public'/ZIP
    assert digest(archive)+'  '+ZIP in (ROOT/'docs/public/labs/archive-checksums.txt').read_text('utf8').splitlines()
    with TemporaryDirectory() as name, ZipFile(archive) as z:
        work=Path(name)
        src=work/"retrieval.py"
        src.write_bytes(z.read("application-retrieval/"+LAB))
        assert src.read_bytes()==(ROOT/LAB).read_bytes()
        def run(filename, code):
            (work/filename).write_bytes(code.encode())
            return subprocess.check_output([sys.executable,"-B","-X","utf8",filename],cwd=work).decode().splitlines()
        example=run("compare_ranks.py",snippet)
        tests=json.loads(run("sweep.py",SWEEP)[0])
        assert tests["checked"]==10001
        for row,line in zip(tests['examples'][:3],example,strict=True):
            assert line==str(row["c"])+" "+str(row["order"].split(','))
        return dict(program=digest(src),archive=digest(archive),snippet=digest(work/'compare_ranks.py'),
                    output=example,**tests)


if __name__=="__main__":
    if not __debug__:
        raise ValueError("Enable assertions")
    record=dict(program=digest(SELF),python=sys.version.split()[0],sources=linked(),figure=roofline(),rrf=ranks(),
                pages={key:digest(BOOK/(key+".md")) for key in CHAPTERS})
    write(SELF.with_suffix(".json"),record)
    print(record['rrf']['orders'])
