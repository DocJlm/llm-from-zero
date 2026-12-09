"""Map each displayed secondary source to the immutable file(s) used in the reading notes."""
from collections import defaultdict
from pathlib import Path
import re
from part17_reader_zip import ROOT,HERE,read,write,digest

MAN = ROOT/"research/manifests"
NOTES = ROOT/"research/reading"
PRIOR = read(HERE/"paper-date-evidence-20261209.json")["rows"]
PAGES = {p["id"]:p for p in read(ROOT/"docs/.vitepress/theme/data/catalog.json")}
RAW = "https://raw.githubusercontent.com/"
ASSETS = defaultdict(list)


def register(manifest, url, path, sha):
    if url and path and sha:
        ASSETS[url].append((manifest,path,sha))


def load():
    for name in ["glm-primary-intake-v1","glm130b-primary-v1","chatglm-primary-v1",
                 "glm45-primary-v1","glmv-primary-v1","glm5-primary-v1","glm-next-primary-v1",
                 "indexcache-primary-v1","tinystories-implementation-v1","tinystories-model-metadata-v1",
                 "gpt-original-code"]:
        m = read(MAN/(name+".json"))
        items = m.get("files",m.get("sources",[]))[:]
        if name.startswith("tinystories-model"):
            items = [f for model in m["models"] for f in model["files"]]
        items += [c for c in m.get("browser_captures",[]) if c["path"].endswith(".rendered.txt")]
        for item in items:
            path = item.get("cache") or item.get("path")
            if item.get("url","").startswith("https://z.ai/blog/") and not str(path).endswith(".rendered.txt"):
                continue
            register(name,item.get("url"),path,item.get("sha256"))
    oss = read(MAN/"openai--gpt-oss.json")
    for f in oss["files"]:
        register("openai--gpt-oss",RAW+"openai/gpt-oss/"+oss["commit"]+"/"+f["path"],
                 ".references/openai/gpt-oss/"+f["path"],f.get("sha256"))


def resolve(url):
    raw = url.replace("https://github.com/",RAW).replace("/blob/","/resolve/" if "huggingface.co/" in url else "/")
    raw = raw.replace("https://arxiv.org/abs/","https://arxiv.org/pdf/")
    if "/tree/" in raw:
        prefix = raw.replace("/tree/","/")+"/"
        hits = [v for key,values in ASSETS.items() if key.startswith(prefix) for v in values]
    else:
        hits = ASSETS.get(raw,[])
    assert hits,url
    files = []
    for name,path,sha in hits:
        file = ROOT/path
        assert file.is_relative_to(ROOT/".references") and digest(file)==sha,(file,url)
        files.append(dict(manifest=name,path=path,sha256=sha))
    return files


def note_for(name,source):
    if name in ("paper-gpt-2018","paper-gpt-2"):
        return "gpt-original-code-primary.md"
    if name=="paper-gpt-oss":
        if source.endswith("/report.py"):
            return "../first-edition-review/gpt-protocols-scoring.json"
        return "gpt-oss-reading.jsonl"
    if source.endswith("2603.12201v1"):
        return "indexcache-primary-v1.md"
    if name=="paper-tinystories":
        return "tinystories-primary-v1.md"
    if source.startswith("https://z.ai"):
        return "glm-next-primary-v1.md"
    short = name.removeprefix("paper-")
    if short=="bebop":
        short="glm-next"
    return short+"-primary-files-v1.jsonl"


def check():
    load()
    rows=[]
    for item in PRIOR:
        key=item["id"]
        page=PAGES[key]
        main=item["primary"]
        assert page["originalUrl"]==main and digest(ROOT/".references"/item["file"])==item["sha256"]
        quote = (ROOT/item["note"]).read_text("utf8").splitlines()
        assert item["date"] in quote[item["date_line"]-1]
        assert main.split("/")[-1] in quote[item["url_line"]-1]
        original,other=[],[]
        for source in page["sources"]:
            url=source["url"]
            if url==main or main.startswith("https://arxiv.org/abs/") and url==main.replace("/abs/","/pdf/"):
                original.append(url)
                continue
            files=resolve(url)
            note=(NOTES/note_for(key,url)).resolve()
            lines=note.read_text("utf8").splitlines()
            assert lines
            for file in files:
                if note.suffix==".jsonl":
                    matches = [n for n,line in enumerate(lines,1) if file["sha256"] in line]
                    assert matches, (note,file["path"])
                    file["record_lines"]=matches
                elif note.suffix==".json":
                    assert file["sha256"] in note.read_text("utf8")
            other.append(dict(url=url,scope=source["version"],files=files,note=note.relative_to(ROOT).as_posix()))
        assert len(original)==1
        field=page.get("sourceChecked","")[:10]
        if field:
            assert field==item["date"],(key,field,item["date"])
        rows.append(dict(id=key,primary_date=item["date"],checked_field=field,original=main,secondary=other))
    return dict(scope="按原始研究日期、固定提交与来源摘要核查。每个 tree 只检查该次清单里选取的文件。获取不代表通读，正文版本栏及逐条阅读记录限定范围。补核评分器的日期在版本说明另列。",rows=rows)


if __name__=="__main__":
    assert __debug__
    result=check()
    write(Path(__file__).with_suffix(".json"),result)
    other=[s for r in result["rows"] for s in r["secondary"]]
    print(len(result["rows"]),len(other),sum(len(s["files"]) for s in other))
