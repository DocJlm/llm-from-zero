"""Map the fenced blocks to the local VitePress output. No extracted code runs here."""
from collections import Counter,defaultdict
from html import unescape
from importlib.metadata import version
import json
import re
import subprocess
import sys
from pathlib import Path
from hashlib import sha256
from markdown_it import MarkdownIt

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
PAIR="reader-links"
HEAD="6db0a880e61050b7026640b880b0c46334eb8bd9"
CAT="docs/.vitepress/theme/data/catalog.json"
SHELL={"shellscript","shell","bash","sh","zsh"}
PATTERN=re.compile(r'<div class="language-([^" ]+)[^"]*"><button title="复制代码" class="copy"></button><span class="lang">[^<]*</span><pre [^>]*><code>(.*?)</code></pre>',re.S)
parser=MarkdownIt("commonmark",{"html":True})


def get(p):
    return json.loads(p.read_bytes())


def digest(data):
    return sha256(data).hexdigest()


def git(*args,stdin=None):
    return subprocess.check_output(["git",*args],input=stdin,cwd=ROOT)


def sources(rev,pages):
    names=[rev+":docs/zh-cn/"+row["slug"]+".md" for row in pages]
    out=git("cat-file","--batch",stdin=("\n".join(names)+"\n").encode())
    start=0
    for p in pages:
        off=out.index(b"\n",start)
        _,kind,size=out[start:off].split()
        assert kind==b"blob"
        raw=out[off+1:off+1+int(size)]
        yield p,raw
        start=off+int(size)+2
    assert start==len(out)


def blocks(raw):
    return [(t.info,t.content,t.map[0]+1,t.map[1]) for t in parser.parse(raw.decode("utf8")) if t.type=="fence"]


def ssr(path):
    text=path.read_text("utf8")
    html=re.search(r"<main\b[^>]*>(.*?)</main>",text,re.S)[1]
    results=[(lang,unescape(re.sub(r"<[^>]+>","",body))) for lang,body in PATTERN.findall(html)]
    buttons=re.findall(r'<div\b[^>]*class="[^"]*language-[^"]*"[^>]*>\s*<button\b[^>]*\bclass="copy"',html)
    assert len(buttons)==len(results),(path,len(buttons),len(results))
    return results


def copied(lang,text):
    if lang in SHELL:
        return re.sub(r"^ *(\$|>) ","",text,flags=re.M).strip()
    return text


def inspect(work):
    pair=get(HERE/(PAIR+"-index.json"))["localPreview"]
    base=pair["commit"]
    pages=json.loads(git("show",base+":"+CAT))
    assert [p["id"] for p in pages]==[p["id"] for p in json.loads(git("show",HEAD+":"+CAT))]
    versions={}
    for mode in ("normal","pages"):
        stamp=work/(mode+"-preview.json")
        assert digest(stamp.read_bytes())==pair[mode]
        info=get(stamp)
        assert info["commit"]==base and not info["deployable"] and not info["uploaded"]
    for row,raw in sources(HEAD,pages):
        versions[row["id"]]=raw
    rows=[]
    counts=Counter()
    warnings=[]
    failures=[]
    for page,old in sources(base,pages):
        key=page["id"]
        raw=versions[key]
        data=blocks(raw)
        if old!=raw:
            assert [x[:2] for x in data]==[x[:2] for x in blocks(old)],key
        src=[t for t in data if t[0]!="mermaid"]
        counts.update(t[0] for t in data)
        path="zh-cn/"+page["slug"]+".html"
        normal=ssr(work/"normal"/path)
        staged=ssr(work/"pages"/path)
        assert normal==staged,key
        if len(normal)!=len(src):
            failures.append((key,len(normal),len(src)))
            continue
        group=[]
        for (lang,code,line,end),(label,shown) in zip(src,normal,strict=True):
            if lang!=label or code.rstrip("\n")!=shown:
                failures.append((key,line,lang,label,code[:80],shown[:80]))
            if code.removesuffix("\n")!=shown:
                warnings.append((key,line,lang,len(code),len(shown)))
            group.append(dict(language=lang,first=line,last=end,source=digest(code.encode()),text=digest(shown.encode()),
                              copied=digest(copied(label,shown).encode())))
        if group:
            rows.append(dict(id=key,path=page["slug"],source=digest(raw),blocks=group))
    print("Counts",len(pages),counts,len(rows),sum(len(r["blocks"]) for r in rows),flush=True)
    print("Different rendered content",len(warnings),warnings[:6],flush=True)
    print("Unresolved",len(failures),failures[:6],flush=True)
    assert not failures
    assert {(key,line) for key,line,lang,n,m in warnings if lang=="text" and n-m==2}=={
        ("model-qwen3",171),("course-inference-model-service",322),("course-retrieval-grounded-answers",361)}
    assert len(warnings)==3
    return dict(baseline=base,source_revision=HEAD,rendering=pair,articles=len(pages),counts=counts,
                compiler=sys.version.split()[0],parser=version("markdown-it-py"),driver=digest(Path(__file__).read_bytes()),
                vitepress=get(ROOT/"node_modules/vitepress/package.json")["version"],
                copy_js=digest((ROOT/"node_modules/vitepress/dist/client/app/composables/copyCode.js").read_bytes()),
                altered=warnings,rows=rows)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    result=inspect(Path(sys.argv[1]))
    (HERE/"reader-code-blocks.json").write_bytes((json.dumps(result,ensure_ascii=False,indent=2)+"\n").encode())
