"""Hash complete ordered KaTeX roots inside each prerendered article."""
from hashlib import sha256
from pathlib import Path
import re
import sys
from part17_reader_zip import ROOT,HERE,read,write,digest

start=re.compile(rb'<span class="katex(?:-display)?"[ >]')
tag=re.compile(rb'</?span(?:[ >])')


def scan(main):
    pos=0
    while match:=start.search(main,pos):
        depth=0
        for node in tag.finditer(main,match.start()):
            depth+=-1 if node[0].startswith(b'</') else 1
            if depth==0:
                pos=node.end()
                assert main[pos-7:pos]==b'</span>'
                yield main[match.start():pos]
                break
        else:
            raise ValueError("unclosed span")


def capture(phase):
    assert phase in ("before","after")
    build=read(HERE/(("field-evidence" if phase=="before" else "math-lean")+"-build.json"))
    source=ROOT/"research/proof-pages-v1/production-math.json"
    rows=read(source)["files"]
    assert len(rows)==509
    traces={}
    for row in rows:
        path=DIST/(row["slug"]+".html")
        html=path.read_bytes()
        assert sha256(html).hexdigest()==row["html_sha256"],path
        main=html[html.index(b"<main"):html.index(b"</main>")]
        spans=list(scan(main))
        assert len(spans)==row["formulas"] and sum(s.startswith(b'<span class="katex-display"') for s in spans)==row["display"],path
        assert all(s.count(b'katex-mathml')==1 and b'<annotation ' in s for s in spans)
        traces[row["slug"]]=[len(spans),sha256(b"\0".join(spans)).hexdigest()]
    print(len(traces),sum(n for n,h in traces.values()))
    return dict(commit=build["commit"],checker=digest(Path(__file__)),source=digest(source),formulas=traces)


DIST=ROOT/"docs/.vitepress/dist/zh-cn"
if __name__=="__main__":
    assert __debug__
    phase=sys.argv[1]
    result=capture(phase)
    if phase=="after":
        assert result["formulas"]==read(HERE/"math-lean-ssr-before.json")["formulas"]
    write(HERE/("math-lean-ssr-"+phase+".json"),result)
