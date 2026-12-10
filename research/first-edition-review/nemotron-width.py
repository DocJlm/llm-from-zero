"""Bind the two builds and check the five model releases at the reader's actual entry points."""
from hashlib import sha256
from importlib import import_module
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

import requests
from part17_reader_zip import ROOT, HERE, read, write, digest

STEM = "nemotron-width"
PRIOR = "08a40b762f54de7dcaa479bc5e1ba857b9044da8"
base = import_module("smol-views")
unpack = import_module("probe-storage").unpack
stage = base.stage
stage.STEM = STEM
stage.RECEIPT = HERE / (STEM + "-stage.json")


def sources(folder, mode, *, prior=PRIOR, stem=STEM, added_ids=("model-nemotron-latent-width",), inherited=()):
    model = import_module("model-source-links")
    current = read(model.CATALOG)
    old_bytes = subprocess.check_output(["git","show",prior+":docs/.vitepress/theme/data/catalog.json"],cwd=ROOT)
    previous = json.loads(old_bytes)
    new_pages = [r for r in current if r["id"] in added_ids]
    assert {r["id"] for r in new_pages} == set(added_ids)
    assert [r for r in current if r["id"] not in added_ids] == previous
    parent = read(HERE/"probe-storage-sources.json")
    original = read(HERE/"m4-cache-source-links.json")
    assert parent["inherited_model_report"] == digest(HERE/"m4-cache-source-links.json")
    records = list(original["records"])
    for previous_stem in inherited:
        response_file = HERE/(previous_stem+"-new-sources.json")
        receipt = read(HERE/(previous_stem+"-sources.json"))
        assert digest(response_file) == receipt["responses_sha256"]
        records.extend(read(response_file))
    old_urls = {r["url"] for r in records}
    assert len(old_urls) == len(records)
    urls = sorted({s["url"] for page in new_pages for s in page["sources"]} - old_urls)
    file = HERE/(stem+"-new-sources.json")
    if mode=="ordinary":
        cache=ROOT/".references"/(stem+"-source-responses")
        cache.mkdir(exist_ok=True)
        with requests.Session() as client:
            fresh=[model.probe(client,u,cache) for u in urls]
        assert all(r["status"] in (200,206) and r["outcome"] in ("pdf_prefix","html_title","html_prefix_without_title") for r in fresh), fresh
        write(file,fresh)
    fresh = read(file)
    assert [r["url"] for r in fresh] == urls
    merged = dict(original,catalog_sha256=digest(model.CATALOG),urls=len(old_urls)+len(fresh),records=records+fresh)
    models=model.verify_rendered(folder,report=merged)
    paper = read(HERE/"paper-original-links-20261211.json")
    assert parent["inherited_paper_report"] == digest(HERE/"paper-original-links-20261211.json")
    probe, = [r for r in previous if r["slug"]=="papers/probe-controls"]
    acl=read(HERE/"probe-storage-new-original.json")
    assert parent["new_public_response"]==digest(HERE/"probe-storage-new-original.json") and acl["url"]==probe["originalUrl"]
    added = dict(acl,papers=[dict(slug=probe["slug"],link=probe["originalUrl"],title=probe["originalTitle"])])
    paper = dict(paper,catalog_sha256=digest(model.CATALOG),records=paper["records"]+[added],pages=paper["pages"]+1)
    renders=import_module("paper-original-links").rendered(folder,paper)
    assert renders["article_links"]==parent["article_links"] and renders["directory_cards"]==parent["paper_cards"]
    result=dict(models=models,papers=renders["directory_cards"],paper_urls=parent["paper_urls"],prior=prior,
                prior_evidence=digest(HERE/"probe-storage-sources.json"),new_model_responses=len(fresh),responses_sha256=digest(file))
    if inherited:
        result["inherited_model_receipts"]={name:digest(HERE/(name+"-sources.json")) for name in inherited}
    report=HERE/(stem+"-sources.json")
    if mode=="ordinary":
        write(report,result)
    else:
        assert read(report)==result
    return result


def browser(cli,port,mode):
    work=ROOT/"tmp"/(STEM+"-"+mode+"-reader")
    work.mkdir(exist_ok=True)
    template=HERE/(STEM+"-reader.js")
    script=work/"run.js"
    config=dict(base=f"http://127.0.0.1:{port}/llm-from-zero/zh-cn/",work=work.as_posix())
    script.write_text(template.read_text("utf8").replace("__CONFIG__",json.dumps(config)),encoding="utf8")
    ui=import_module("kimi-sparse").exercise(cli,script)
    with TemporaryDirectory() as tmp:
        folder,receipt=unpack(work,Path(tmp).resolve(),"latent-width","latent-width")
        out=subprocess.check_output([sys.executable,"-I","-S","-B","labs/179-strip-block-search/latent_routes.py"],cwd=folder)
        lines=out.decode().splitlines()
        assert lines==["(2, 1, 0, 0) -> (2, 1) expert 0 -> (4, 1, 3, 0)",
                       "(2, 1, 3, 4) -> (2, 1) expert 1 -> (1, 1, 0, 4)",
                       "(2, 1, 3, 5) -> (2, 1) expert 1 -> (1, 1, 0, 5)", "checked 256 full-width inputs"]
    ui.update(template=digest(template),zip=receipt,output=lines,
              screenshots={str(w):digest(work/f"releases-{w}.png") for w in (320,390,1280)})
    write(HERE/(STEM+"-"+mode+"-browser.json"),ui)
    print([(r["width"],r["overflow"],r["after"]-r["before"]) for r in ui["layouts"]],lines[-1],flush=True)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions.")
    action=sys.argv[1]
    if action=="bind":
        base.bind(STEM, STEM)
    elif action=="stage":
        stage.build()
    elif action=="browser":
        browser(sys.argv[2],int(sys.argv[3]),sys.argv[4])
    elif action=="sources":
        print(sources(Path(sys.argv[2]),sys.argv[3]))
    else:
        raise ValueError(action)
