"""Verify both previews, copy handler outputs, example runs, and actual source placements."""
import json
from collections import Counter
from importlib import import_module
from pathlib import Path
import re
import sys
import subprocess
from part17_reader_zip import HERE,ROOT,read,write,digest

scan=import_module("reader-link-http")
internal=import_module("production-links-20261209")


current=import_module("code-review-blocks")
review=import_module("reader-link-review")
fragment=import_module("reader-fragment-review")


def report(label):
    return HERE/("code-review-"+label+".json")


# Recompare each stored per-button digest. No writes to the operating system clipboard.
def replay(work,mode,current):
    prefix="code-review" if current else "reader-code"
    inputs=work/(mode+"-copy-input.json") if current else HERE/"reader-code-blocks.json"
    captured=HERE/f"{prefix}-copy-{mode}.json"
    results=read(captured)
    inventory=read(inputs)
    assert results["baseline"]==inventory["baseline"] and results["local_only"] and not results["system_clipboard"]
    assert digest(inputs)==results["inventory"]
    assert all(digest(HERE/k)==v for k,v in results["scripts"].items())
    assert results["mode"]==mode and results["stamp"]==digest(work/(mode+"-preview.json"))==inventory["rendering"][mode]
    pages=inventory["rows"]
    index=0
    counts=Counter()
    for chunk in results["observed"]:
        assert chunk["first"]==index
        run=work/(mode+f"-copy-{index:04d}.js")
        file=run.with_suffix(".json")
        assert digest(file)==chunk["receipt"] and digest(run)==chunk["script"]
        batch=read(file)
        assert batch["source"]==dict(stamp=results["stamp"],runner=digest(run),inventory=digest(inputs))
        assert not batch["result"]["errors"]
        rows=batch["result"]["writes"]
        assert len(rows)==chunk["pages"]
        for row in rows:
            source=pages[index]
            assert row["id"]==source["id"]
            for b,actual in zip(source["blocks"],row["results"],strict=True):
                assert actual==dict(text=b["text"],copied=b["copied"],title="复制代码",feedback=True)
                counts[b["language"]]+=1
            index+=1
    assert index==results["pages"]==len(pages)==352 and counts==results["counts"]
    assert counts.total()==results["total"]==1832
    return captured,inventory,results


def code_receipts(prior,work):
    files=[HERE/"reader-code-blocks.json",report("python"),report("protocol")]
    old,examples,tests=map(read,files)
    files.append(report("json"))
    records=read(files[-1])
    assert records["driver"]==digest(HERE/"code-review-json.py") and records["commit"]==current.HEAD
    assert records["bundle"]==tests["qwen"]["archive"]
    assert records["counts"]==dict(json=123,jsonl=4) and records["jsonl_records"]==11
    assert len(records["fixtures"])==29 and records["unittest"]==6 and len(records["examples"])==5
    assert old["driver"]==digest(HERE/"reader-code-blocks.py")
    assert old["copy_js"]==digest(ROOT/"node_modules/vitepress/dist/client/app/composables/copyCode.js")
    assert examples["driver"]==digest(HERE/"code-review-python.py")
    assert examples["bundle"]==digest(ROOT/"docs/public/labs/first-four-labs/first-four-labs.zip")
    assert tests["driver"]==digest(HERE/"code-review-protocol.py")
    assert tests["inventory"]==digest(files[0]) and tests["commit"]==examples["commit"]==current.HEAD
    assert tests["sse"]["client"]==digest(ROOT/"labs/80-model-service/client.py")
    assert tests["sse"]["cuts"]==3552 and tests["sse"]["single_byte_runs"]==9
    for row in tests["sse"]["rows"]:
        assert row["events"]==4+int(row["done"]) and row["done"]==(row["count"]==2)
        assert row["status"]==("completed_stop" if row["done"] else "incomplete")
    qs=tests["qwen"]["rows"]
    assert len(qs)==13 and qs[0]["lengths"]==[359,360,360]
    assert [x["file"] for x in qs if not x["decoded_identical"]]==["R13.txt"]
    assert all(x["last_ids"]==[151668,198,271] and len(set(x["id_hashes"]))==3 for x in qs)
    assert {run["python"] for run in examples["runs"]}=={"3.12.4","3.13.7"}
    for mode in ("normal","pages"):
        a,original,first=replay(prior,mode,False)
        b,plan,last=replay(work,mode,True)
        meta=report("blocks-"+mode)
        row=read(meta)
        assert row["baseline"]==plan["baseline"]==current.HEAD
        assert row["inventory"]==last["inventory"] and row["prior"]==digest(files[0])
        assert row["driver"]==digest(HERE/"code-review-blocks.py")
        assert row["row_digest"]==scan.digest(json.dumps(plan["rows"]).encode())
        assert row["compiled"]==507 and len(row["syntax"])==4
        files.extend([a,b,meta])
        copied={}
        changes={}
        for earlier,now in zip(original["rows"],plan["rows"],strict=True):
            assert earlier["id"]==now["id"] and earlier["path"]==now["path"]
            for before,after in zip(earlier["blocks"],now["blocks"],strict=True):
                key=now["id"]
                copied[key+":"+str(after["first"])]=after["copied"]
                if before["copied"]!=after["copied"]:
                    assert key not in changes
                    changes[key]=after["copied"]
        assert changes=={c["id"]:c["now"] for c in row["changed"]}
        assert changes.keys()==current.EXPECTED
        assert records["stamps"][mode]==last["stamp"]
        for example in records["rows"]:
            assert copied[example["id"]+":"+str(example["line"])]==example["sha256"]
        assert all(copied["course-structured-output:"+str(x["line"])]==x["sha256"] for x in records["examples"])
        assert all(changes[k]==v for k,v in tests["text"].items())
        for run in examples["runs"]:
            assert run["compiled"]==507 and len(run["syntax"])==4 and run["tests"]==len(run["calls"])==18
            assert all(copied[k]==v for k,v in run["blocks"].items())
        assert last["counts"]==first["counts"] and not last["system_clipboard"]
    return files


def verify(root,prior):
    names=["index","search","search-cases","downloads","pages-downloads",
           "keyboard-normal","keyboard-pages","assets-normal","assets-pages"]
    files=[report(name) for name in names]
    index,search,plan,allzip,small,b1,b2,a1,a2=map(read,files)
    files+=code_receipts(prior,root)
    files.append(HERE/"reader-links-evidence.json")
    evidence=read(files[-1])
    expected=Counter((*fragment.update(x["url"],f),p) for x in evidence["records"] for p,f in x["uses"])
    stamp=index["localPreview"]
    head=stamp["commit"]
    assert not stamp["uploaded"] and not stamp["deployable"]
    assert stamp==search["localPreview"] and head==current.HEAD
    assert all(digest(HERE/k)==v for k,v in evidence["scripts"].items())
    assert all(r["commit"]==head for r in [index,search,allzip,small,b1,b2,a1,a2])
    for name,target,driver in [("index",index,"driver"),("search",search,"checker")]:
        assert target[driver]==digest(HERE/f"local-preview-{name}.mjs")
    assert search["plan"]==digest(report("search-cases")) and search["baseline"]==digest(HERE/plan["baseline"])
    assert search["total"]==search["identicalHitSets"]==731 and not index["added"]
    assert not subprocess.check_output(["git","diff","--name-only",head,"--","docs","scripts","labs",
                     "package.json","package-lock.json","preview.config.mjs"],cwd=ROOT)
    original=HERE/"reader-links-downloads.json"
    files.append(original)
    assert read(original)["files"]==allzip["files"]
    spec=read(ROOT/"scripts/pages-downloads.json")
    live={row["path"]:row for row in allzip["files"]}
    rel={r["path"]:r for r in spec["release"]}
    assert len(live)==allzip["archives"]==197 and len(rel)==evidence["rehearsal"]["additional_urls"]==29
    assert small["files"]==[r for r in allzip["files"] if r["path"] not in rel]
    assert small["archives"]==168 and allzip["relative_references"]==825
    for name,row in rel.items():
        assert all(live[name][k]==row[k] for k in ("sha256","bytes"))
    result={}
    shots={}
    for i,(kind,zipfile,browser,assets) in enumerate([("normal",allzip,b1,a1),("pages",small,b2,a2)]):
        folder=root/kind
        build=read(root/(kind+"-preview.json"))
        assert build["commit"]==head and not build["deployable"] and not build["uploaded"]
        assert build["driver"]==digest(HERE/"local-book-preview.mjs")
        assert digest(root/(kind+"-preview.json"))==stamp[kind]==browser["stamp"]==zipfile["stamp"]==assets["stamp"]
        assert assets["driver"]==digest(HERE/"local-preview-assets.py") and assets["kind"]==kind
        assert assets["checked"]==len(build["virtual"]) and assets["excluded_head_404"]==49*i
        assert assets["local_only"] and browser["local_only"] and zipfile["local_only"]
        assert not zipfile["missing"] and zipfile["driver"]==digest(HERE/"local-preview-downloads.py")
        assert browser["port"]==assets["port"]==zipfile["port"]
        assert not browser["errors"] and len(browser["visits"])==10
        assert all(digest(HERE/k)==v for k,v in browser["files"].items())
        shots[kind]={}
        edits={c["id"]:c for c in read(report("blocks-"+kind))["changed"]}
        for v in browser["visits"]:
            assert v["opacity"]>0 and v["outline"]!="none" and v["keyboard"]
            assert v["sha"]==edits[v["id"]]["now"] and v["copied"] and v["hit"] and v["inPage"]
            assert v["screenshot"]==digest(root/v["name"])
            shots[kind][v["name"].removeprefix(kind+"-")]=v["screenshot"]
        assert len(shots[kind])==10
        assert index[kind]["index"]==search["indexes"][i]["asset"]
        assert index[kind]["sections"]==9517 and index[kind]["math"]==20717
        internal.DIST=folder
        data=internal.check()
        data["build"]=head
        assert not data["unresolved_body_targets"] and not data["mismatches"] and data["page_count"]==554
        refs=scan.links(root,kind,scan.read(scan.CAT))
        prefix=scan.OWN+"/releases/download/first-edition-rehearsal/"
        slug={r["id"]:"zh-cn/"+r["slug"]+".html" for r in scan.read(scan.CAT)}
        public=Counter((u,f,p) for u,uses in refs.items() if not scan.own(u) for p,f in uses)
        assert public==expected
        catalog={r["id"]:r for r in scan.read(scan.CAT)}
        panels=review.panels(folder,catalog)
        assert panels["entries"]==2195 and panels["panels"]==547
        own=review.own_objects({u:v for u,v in refs.items() if scan.own(u) and not u.startswith(prefix)},head,catalog)
        assert own["git_objects"]==811 and own["addresses"]==812
        observed={k:{slug[p] for p,f in uses} for k,uses in refs.items() if k.startswith(prefix)}
        assert observed==({prefix+Path(k).name:set(live[k]["from_pages"]) for k in rel} if i else {})
        result[kind]=dict(static_links=data,panels=panels,git=own,external=public.total(),zip_urls=zipfile["archives"],external_zips=len(observed),
                          local_build={k:v for k,v in build.items() if k!="virtual"},
                          virtual_types=Counter(Path(r["path"]).suffix for r in build["virtual"]))
    assert result["normal"]["static_links"]==result["pages"]["static_links"]
    assert shots["normal"].keys()==shots["pages"].keys()
    log=root/"test.log"
    test={k:int(v) for k,v in re.findall(r"^# (tests|pass|fail|cancelled|skipped|todo) (\d+)\s*$",log.read_text("utf8"),re.M)}
    assert test==dict(tests=640,**{"pass":640},fail=0,cancelled=0,skipped=0,todo=0)
    return dict(commit=head,driver=digest(Path(__file__)),inputs={f.name:digest(f) for f in files},
                test=test,test_log=digest(log),local_only=True,deployable=False,uploaded=False,
                screenshot_differences=[k for k,v in shots["normal"].items() if shots["pages"][k]!=v],**result)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    result=verify(Path(sys.argv[1]),Path(sys.argv[2]))
    write(report("checked"),result)
    print(result["normal"]["static_links"]["body_local_links"],result["screenshot_differences"])
