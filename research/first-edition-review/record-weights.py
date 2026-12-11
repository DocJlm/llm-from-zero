"""Compare all record splits and score masks in a regular site and a Pages rehearsal."""
from importlib import import_module
import json
import os
import sys
import subprocess
from hashlib import sha256

from part17_reader_zip import ROOT,HERE,read,write,digest

NAME="record-weights"
previous=import_module("factuality-units")
stage=previous.stage
cli_cases=import_module("record-weights-cases")
NORMAL=stage.rehearsal_root()/"normal" if os.environ.get("LLM_BOOK_REVIEW_DIR") else ROOT/"docs/.vitepress/dist"
ORDINARY_PORT=4271 if os.environ.get("LLM_BOOK_REVIEW_DIR") else 4270
import_module("pages-rehearsal").NORMAL=NORMAL
import_module("shelf-edition-assets").NORMAL=NORMAL
stage.STEM=NAME
stage.RECEIPT=HERE/(NAME+"-stage.json")
QUERIES=[["拆开一行会多出一次达标吗","labs/practice-audit#split-one-record"],["两个平均数相等就没漏掉提示吗","labs/tinystories-audit#hide-a-prompt"],["还有两题没审完能给出什么范围","course/16-multimodal/multimodal-evidence-assistant#review-bounds"]]
TINY=["多出的三千多万字节装了什么","models/tinystories#mask-storage"]
TITLES=[["为什么正确率没变，达标次数却变了？","逐次平均和按题平均会一起变化吗？","只有原始四行，能知道小林先做对了哪几题吗？"],["只少一次三分，哪个分母先变了？","两个平均数都是 7.5，为什么还要查缺失？","三个提示都在，两种平均数就一定相同吗？"],["核对视图、补边和取整方向","核对两个右端点与空选择","分别检查位置和证据内容","核对旧笔记、当前版本和可见范围","比较四次重试会写入什么","分开算四个比例，再看空分母"]]


def catalog_review(folder):
    # Bind all pre-existing entries to the last reviewed catalog.
    model=import_module("model-source-links")
    original=subprocess.check_output(["git","show","b1bf15b3e:docs/.vitepress/theme/data/catalog.json"],cwd=ROOT)
    base=read(HERE/"adapter-reload-sources.json")
    assert sha256(original).hexdigest()==base["catalog"]
    old=json.loads(original)
    current=read(model.CATALOG)
    added=["model-gpt6-factuality","paper-gpt62-system-cards","lab-factuality-units"]
    frozen=json.loads(subprocess.check_output(["git","show","8444b584c:docs/.vitepress/theme/data/catalog.json"],cwd=ROOT))
    assert [p for p in frozen if p["id"] not in added]==old
    assert [p for p in current if p["id"]!="model-tinystories"]==[p for p in frozen if p["id"]!="model-tinystories"]
    old_tiny,=[p for p in frozen if p["id"]=="model-tinystories"]
    tiny,=[p for p in current if p["id"]=="model-tinystories"]
    saved=HERE/"record-weights-new-sources.json"
    assert digest(saved)=="90d524443f4337994595a71b82edf83609a36f5b93d92127a6c44ea82116b826"
    fixed=read(saved)
    assert all(r["status"]==200 and r["url"]==r["final"] and r["url"].split("/")[-3] in r["title"] for r in fixed)
    assert [x["url"] for x in tiny["sources"][-6:]]==[r["url"] for r in fixed]
    before=old_tiny["sources"]
    r,=[s for s in before if s["title"]=="TinyStories-1M配置"]
    r["version"]="配置全文，另对回固定存档中的字段与形状"
    assert tiny==dict(old_tiny,sourceChecked="2026-12-11T00:00:00.000Z",sources=before+tiny["sources"][-6:])
    assert sorted(p["id"] for p in current if p["id"] in added)==sorted(added)
    family,paper,lab=([p for p in current if p["id"]==key][0] for key in added)
    note=ROOT/"research/reading/gpt6-comparison-20261211.json"
    assert digest(note)=="b90184945e466b403158884272a4c4bcf1ca8c4c62c21d2d9fc2193267a60506"
    fresh=[dict(r["html"],outcome="html_title") for r in read(note)["records"].values()]
    assert all(r["status"]==200 and r["url"]==r["final"] and r["title"] for r in fresh)
    assert [v["url"] for v in family["sources"]]==[r["url"] for r in fresh]
    for p in [paper,lab]:
        assert all(v["url"] in {r["url"] for r in fresh} for v in p["sources"])
    stamp=digest(model.CATALOG)
    proof=read(HERE/"m4-cache-source-links.json")
    records=list(proof["records"])
    for name in ("nemotron-width","history-state","claude-repairs"):
        raw=HERE/(name+"-new-sources.json")
        assert digest(raw)==read(HERE/(name+"-sources.json"))["responses_sha256"]
        records.extend(read(raw))
    records.extend(fresh+fixed)
    assert len({r["url"] for r in records})==len(records)
    proof.update(records=records,urls=len(records),catalog_sha256=stamp)
    models=model.verify_rendered(folder,report=proof)
    assert models==dict(base["models"],model_pages=103,placements=434,public_urls=420)
    papers=read(HERE/"paper-original-links-20261211.json")
    for slug,file,expected in [
        ("papers/probe-controls","probe-storage-new-original.json",read(HERE/"probe-storage-sources.json")["new_public_response"]),
        ("papers/deepseek-v32","dsa-reader-paper-deepseek-v32.json",read(HERE/"dsa-reader-sources.json")["paper_responses"]["paper-deepseek-v32"]),
        ("papers/swe-test-scope","claude-repairs-paper-swe-test-scope.json",read(HERE/"claude-repairs-sources.json")["paper_responses"]["paper-swe-test-scope"])]:
        assert digest(HERE/file)==expected
        article=read(HERE/file)
        p,=[v for v in old if v["slug"]==slug]
        assert article["status"]==200 and article["url"]==p["originalUrl"] and p["originalTitle"] in article["title"]
        papers["records"].append(dict(article,papers=[dict(slug=slug,link=article["url"],title=p["originalTitle"])]))
    article,=[r for r in fresh if r["url"]==paper["originalUrl"]]
    assert paper["originalTitle"] in article["title"]
    papers["records"].append(dict(article,papers=[dict(slug=paper["slug"],link=article["url"],title=paper["originalTitle"])]))
    assert len({p["url"] for p in papers["records"]})==len(papers["records"])==base["paper_urls"]+1
    papers.update(catalog_sha256=stamp,pages=base["papers"]+1,urls=base["paper_urls"]+1)
    rendered=import_module("paper-original-links").rendered(folder,papers)
    assert rendered["directory_cards"]==papers["pages"] and rendered["article_links"]==dict(base["links"],exact=122)
    return dict(catalog=stamp,previous_receipt=digest(HERE/"factuality-units-sources.json"),
                responses_sha256=digest(saved),historical_responses=digest(note),models=models,papers=papers["pages"],
                paper_urls=papers["urls"],links=rendered["article_links"])


def sources(folder,mode):
    source=catalog_review(folder)
    check=import_module("factuality-units-code")
    check.NAME=NAME
    code=check.sources(folder)
    old_links=read(HERE/"factuality-units-code.json")
    assert code["checks"]==old_links["checks"] and code["labs"]==old_links["labs"]
    assert code["catalog"]==source["catalog"]
    entries=import_module("exercise-entries")
    current=entries.audit(folder)
    old=read(HERE/"factuality-units-entries.json")
    assert sorted(slug for group in old["without_panels"].values() for slug in group)==sorted(
        target.split("#")[0] for q,target in QUERIES)
    assert current["without_panels"]=={}
    assert current["literal_backticks"]==[]
    assert current["media_only"]==old["media_only"] and current["inline_titles"]==old["inline_titles"]
    for kind,last in old["categories"].items():
        delta={"course":1,"lab":2}.get(kind,0)
        extra=6 if delta else 0
        assert current["categories"][kind]==dict(last,with_panels=last["with_panels"]+delta,
                questions=last["questions"]+extra,authored=last["authored"]+extra)
    for key,record in [("sources",source),("entries",current),("code",code)]:
        destination=HERE/(NAME+"-"+key+".json")
        if mode=="ordinary":
            write(destination,record)
        else:
            assert record==read(destination)
    return source


def ordinary():
    sources(NORMAL,"ordinary")
    paths=import_module("context-routes").check(NORMAL)
    assert not paths["missing"]
    write(HERE/(NAME+"-routes.json"),paths)
    prod=import_module("production-links-20261209")
    prod.DIST=NORMAL
    links=prod.check()
    assert links["page_count"]==len(read(prod.CATALOG)) and not links["mismatches"] and not links["unresolved_body_targets"]
    links["build"]=read(HERE/(NAME+"-build.json"))["commit"]
    write(HERE/(NAME+"-links.json"),links)
    print(links["page_count"],links["body_local_links"],links["local_fragments"],paths["edges"])


def driver(cli,port,mode,task):
    work=ROOT/"tmp"/(NAME+"-"+mode+"-reader")
    work.mkdir(exist_ok=True)
    is_position=task=="positions"
    template=HERE/("factuality-units-positions.js" if is_position else NAME+".js")
    root=f"http://127.0.0.1:{port}/llm-from-zero/zh-cn"
    data=read(cli_cases.MANIFEST)
    if is_position:
        config=dict(root=root,slugs=[dest.split("#")[0] for _,dest in QUERIES+[TINY]])
    else:
        facts=read(ROOT/"labs/125-tinystories-audit/facts-v1.json")["models"]
        sizes={}
        for item in facts:
            prefix="roneneldan/TinyStories-"
            k=item["repository"].removeprefix(prefix)
            if k.startswith("Inst"):
                continue
            d=item["hidden_size"]
            sizes[k]=[d*(v+t)+item["layers"]*(12*d*d+10*d)+2*d for v,t in [(50257,2048),(10000,512)]]
        assert len(sizes)==7 and sizes["1M"]==[3745984,1071232]
        ledger=read(ROOT/"research/reading/tinystories-storage-20261211.json")
        assert ledger["different_parameter_arrays"]==108
        fixed=read(HERE/"record-weights-new-sources.json")
        config=dict(root=root+"/",work=work.as_posix(),probes=QUERIES,titles=TITLES,tiny=TINY,
                    sizes=sizes,urls=[v["url"] for v in fixed],
                    samples=dict(splits=data["splits"],masks=data["masks"]))
    script=work/template.name
    script.write_text(template.read_text("utf8").replace("__CONFIG__",json.dumps(config)),encoding="utf8")
    result=import_module("kimi-sparse").exercise(cli,script)
    assert not result["errors"],result["errors"]
    result["script"]=digest(template)
    if is_position:
        assert len(result["cases"])==8
        assert all(c["removed"] and len(c["checks"])==2 for c in result["cases"])
        if mode=="staged":
            prior=read(HERE/(NAME+"-ordinary-positions.json"))
            for a,b in zip(prior["cases"],result["cases"],strict=True):
                assert all(a[k]==b[k] for k in ("width","slug","ordinal","excerpt","heading"))
        print(mode,"positions",len(result["cases"]),flush=True)
    else:
        assert len(result["questions"])==36 and len(result["hits"])==12
        assert len(result["totals"])==42
        assert result["downloads"]==["first-four-labs.zip","tinystories-audit-v2.zip"]
        assert cli_cases.cases(work)==data
        result["replay"]=digest(cli_cases.MANIFEST)
        split,mask,review=[c["states"] for c in result["checks"] if c["width"]==390]
        assert split==[row[:3] for row in data["splits"]] and len(split)==110
        assert mask==[row[0] for row in data["masks"]] and len(mask)==64 and len(review)==7
        result["screenshots"]={f"{i}-{w}":digest(work/f"{i}-{w}.png") for w in (320,390,1280) for i in range(3)}
        if mode=="staged":
            prior=read(HERE/(NAME+"-ordinary-browser.json"))
            assert all(v==prior[k] for k,v in result.items() if k!="screenshots")
        print(mode,len(result["questions"]),len(result["hits"]),[len(c["states"]) for c in result["checks"]],flush=True)
    write(HERE/(NAME+"-"+mode+"-"+task+".json"),result)


def browser(cli,port,mode,stage_folder):
    driver(cli,port,mode,"browser")
    driver(cli,port,mode,"positions")
    if mode=="staged":
        import_module("record-weights-width").verify(cli,port,mode,stage_folder/"pages")


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    if sys.argv[1:]==["ordinary"]:
        ordinary()
    elif sys.argv[1:]==["stage"]:
        stage.build()
    elif sys.argv[1] in ("browser","positions") and len(sys.argv)==3:
        driver(sys.argv[2],ORDINARY_PORT,"ordinary",sys.argv[1])
    else:
        raise ValueError(sys.argv[1:])
