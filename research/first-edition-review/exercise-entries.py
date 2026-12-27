"""Check disclosure structure in the rendered book. A disclosure need not be an exercise."""
from collections import Counter
from hashlib import sha256
from html.parser import HTMLParser
import json
from html import unescape
from pathlib import Path
import re
import sys

from part17_reader_zip import ROOT,HERE,read,write,digest

CATALOG=ROOT/"docs/.vitepress/theme/data/catalog.json"
INLINE="course/16-multimodal/multimodal-evidence-assistant"


class Panels(HTMLParser):
    def __init__(self):
        super().__init__()
        self.stack=[]
        self.panels=[]

    def handle_starttag(self,tag,attrs):
        if tag=="details":
            classes=dict(attrs).get("class","").split()
            role="question" if "check-question" in classes else "container" if "custom-block" in classes else "other"
            panel=dict(role=role,title=[],body=[],media=[],slot="before")
            self.stack.append(panel)
            self.panels.append(panel)
        elif tag in {"img","video","audio"} and self.stack:
            attr=dict(attrs)
            if attr.get("src") and self.stack[-1]["slot"]=="body":
                self.stack[-1]["media"].append((attr["src"],attr.get("alt") or attr.get("aria-label")))
        elif tag=="summary":
            assert self.stack and self.stack[-1]["slot"]=="before"
            self.stack[-1]["slot"]="title"

    def handle_data(self,data):
        if self.stack and data.strip():
            current=self.stack[-1]
            assert current["slot"]!="before", data[:100]
            current[current["slot"]].append(data)

    def handle_endtag(self,tag):
        if tag=="summary":
            assert self.stack and self.stack[-1]["slot"]=="title"
            self.stack[-1]["slot"]="body"
        elif tag=="details":
            panel=self.stack.pop()
            assert panel.pop("slot")=="body"
            for key in ["title","body"]:
                panel[key]=" ".join("".join(panel[key]).split())
            assert panel["title"] and (panel["body"] or panel["media"]), panel["title"]

    def scan(self,html):
        # Ignore the large navigation and formula markup outside disclosures.
        depth=0
        for match in re.finditer(r"</?details\b[^>]*>",html):
            if match[0].startswith("</"):
                assert depth>0
                depth-=1
                if not depth:
                    self.feed(html[start:match.end()])
                    assert not self.stack
            else:
                if not depth:
                    start=match.start()
                depth+=1
        self.close()
        assert depth==0 and not self.stack
        return self.panels


def question_count(source):
    """Count class tokens independently of order, additional classes and quote style."""
    class Questions(HTMLParser):
        count = 0

        def handle_starttag(self, tag, attrs):
            if tag == "details" and "check-question" in (dict(attrs).get("class") or "").split():
                self.count += 1

    parser = Questions()
    for opening in re.findall(r"<details\b[^>]*>", source):
        parser.feed(opening)
    parser.close()
    return parser.count


def audit(dist):
    stats={}
    plain={}
    signature=sha256()
    inline=[]
    issues=[]
    media_only=[]
    backticks=[]
    for page in read(CATALOG):
        kind=page["kind"]
        if kind not in {"course","paper","model","lab"}:
            continue
        slug=page["slug"]
        source=(ROOT/"docs/zh-cn"/(slug+".md")).read_text("utf8")
        html=(dist/"zh-cn"/(slug+".html")).read_text("utf8")
        main=html.split("<main ",1)[1].split("</main>",1)[0]
        try:
            panels=Panels().scan(main)
            raw=len(re.findall(r"<details\b",source))
            containers=len(re.findall(r"^:::\s*details\b",source,re.M))
            for panel in panels:
                if chr(96) in panel["title"]:
                    backticks.append([slug,panel["title"]])
                if not panel["body"]:
                    for src,label in panel["media"]:
                        assert label and src.startswith("/llm-from-zero/labs/")
                        assert (dist/src.removeprefix("/llm-from-zero/")).stat().st_size>0
                    media_only.append([slug,panel["title"],len(panel["media"])])
            roles=Counter(p["role"] for p in panels)
            # Diagram and lab components add disclosures of their own. Check book
            # titles in source order, allowing extra component output between them.
            assert roles["container"]==containers
            expected=[unescape(re.sub(r"</?code>","",m[1]) if m[1] else m[2].replace(chr(96),""))
                      for m in re.finditer(r"<summary\b[^>]*>(.*?)</summary>|^:::[ \t]*details[ \t]+(.*)$",source,re.M)]
            assert len(expected)==raw+containers,(raw,containers,len(expected))
            cursor=iter(panels)
            for title in expected:
                assert any(row["title"]==" ".join(title.split()) for row in cursor),title
            assert roles["question"]==question_count(source), (slug, roles["question"], question_count(source))
            if slug==INLINE:
                for i,ch in enumerate("一二三四五六",15):
                    match,=re.findall(r"<h3\b[^>]*>8\."+str(i)+" 练习"+ch+r"：(.*?)</h3>(.*?)(?=<h[23]\b|\Z)",main,re.S)
                    name,body=match
                    title=name.split("<a ")[0].strip()
                    prompt,=re.findall(r"<strong>题目。</strong>(.*?)</p>",body,re.S)
                    answer,=re.findall(r"<strong>(?:分析|计算|推导)。</strong>(.*)",body,re.S)
                    assert title and prompt.strip() and answer.strip()
                    inline.append(title)
            if not expected:
                plain.setdefault(kind,[]).append(slug)
            stats.setdefault(kind,Counter()).update(pages=1,with_panels=int(bool(expected)),authored=len(expected),
                                                    additional=len(panels)-len(expected),
                                                    questions=roles["question"],containers=containers)
            signature.update(json.dumps([slug,panels],ensure_ascii=False).encode())
        except Exception as exc:
            print(slug,repr(exc)[:115],flush=True)
            issues.append(slug)
    assert not issues,len(issues)
    assert len(set(inline))==6
    assert plain=={}, plain
    return dict(categories=stats,without_panels=plain,inline_titles=inline,
                media_only=media_only,literal_backticks=backticks,content_sha256=signature.hexdigest())


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Run without -O")
    first=audit(ROOT/"docs/.vitepress/dist")
    print(first["categories"],first["content_sha256"],flush=True)
    if len(sys.argv)==2:
        staged=Path(sys.argv[1])
        assert staged.resolve()!=(ROOT/"docs/.vitepress/dist").resolve()
        assert first==audit(staged)
        write(HERE/"exercise-entries.json",dict(catalog=digest(CATALOG),**first))
