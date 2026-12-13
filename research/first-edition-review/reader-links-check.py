"""Verify both local renderings, HTTP archives, browser interaction and the external link evidence."""
from collections import Counter
from importlib import import_module
from pathlib import Path
import re
import sys
import subprocess
from part17_reader_zip import HERE,ROOT,read,write,digest

scan=import_module("reader-link-http")
internal=import_module("production-links-20261209")


def report(label):
    return HERE/("reader-links-"+label+".json")


def verify(root):
    names=["index","search","search-cases","evidence","downloads","pages-downloads",
           "browser-normal","browser-pages","assets-normal","assets-pages"]
    files=[report(name) for name in names]
    index,search,plan,evidence,allzip,small,b1,b2,a1,a2=map(read,files)
    stamp=index["localPreview"]
    head=stamp["commit"]
    assert not stamp["uploaded"] and not stamp["deployable"]
    assert stamp==search["localPreview"]==evidence["source"]
    assert evidence["catalog"]==digest(scan.CAT)
    assert all(digest(HERE/k)==v for k,v in evidence["scripts"].items())
    assert all(r["commit"]==head for r in [index,search,evidence,allzip,small,b1,b2,a1,a2])
    for name,target,driver in [("index",index,"driver"),("search",search,"checker")]:
        assert target[driver]==digest(HERE/f"local-preview-{name}.mjs")
    assert search["plan"]==digest(report("search-cases")) and search["baseline"]==digest(HERE/plan["baseline"])
    assert search["total"]==search["identicalHitSets"]==731 and not index["added"]
    assert not subprocess.check_output(["git","diff","--name-only",head,"--","docs","scripts","labs",
                     "package.json","package-lock.json","preview.config.mjs"],cwd=ROOT)
    original=HERE/"lab58-version-downloads.json"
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
        assert not browser["outbound"] and not browser["failures"]
        assert all(digest(HERE/k)==v for k,v in browser["drivers"].items())
        assert all(digest(folder/"zh-cn"/(s+".html"))==v for s,v in browser["pages"].items())
        assert len(browser["pages"])==5 and len(browser["visits"])==len(browser["screenshots"])==10
        assert all(digest(root/k)==v for k,v in browser["screenshots"].items())
        assert all(v["first"] and all(a["visible"] and a["contained"] and a["focused"] for a in v["checked"])
                   for v in browser["visits"])
        shots[kind]={k.removeprefix(kind+"-"):v for k,v in browser["screenshots"].items()}
        assert index[kind]["index"]==search["indexes"][i]["asset"]
        assert index[kind]["sections"]==9517 and index[kind]["math"]==20717
        internal.DIST=folder
        data=internal.check()
        data["build"]=head
        assert not data["unresolved_body_targets"] and not data["mismatches"] and data["page_count"]==554
        refs=scan.links(root,kind,scan.read(scan.CAT))
        prefix=scan.OWN+"/releases/download/first-edition-rehearsal/"
        slug={r["id"]:"zh-cn/"+r["slug"]+".html" for r in scan.read(scan.CAT)}
        observed={k:{slug[p] for p,f in uses} for k,uses in refs.items() if k.startswith(prefix)}
        assert observed==({prefix+Path(k).name:set(live[k]["from_pages"]) for k in rel} if i else {})
        result[kind]=dict(static_links=data,zip_urls=zipfile["archives"],external_zips=len(observed),
                          local_build={k:v for k,v in build.items() if k!="virtual"},
                          virtual_types=Counter(Path(r["path"]).suffix for r in build["virtual"]))
    assert result["normal"]["static_links"]==result["pages"]["static_links"]
    assert shots["normal"].keys()==shots["pages"].keys()
    log=root/"test.log"
    test={k:int(v) for k,v in re.findall(r"^# (tests|pass|fail|cancelled|skipped|todo) (\d+)\s*$",log.read_text("utf8"),re.M)}
    assert test==dict(tests=637,**{"pass":637},fail=0,cancelled=0,skipped=0,todo=0)
    return dict(commit=head,driver=digest(Path(__file__)),inputs={f.name:digest(f) for f in files},
                test=test,test_log=digest(log),local_only=True,deployable=False,uploaded=False,
                screenshot_differences=[k for k,v in shots["normal"].items() if shots["pages"][k]!=v],**result)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    result=verify(Path(sys.argv[1]))
    write(report("checked"),result)
    print(result["normal"]["static_links"]["body_local_links"],result["screenshot_differences"])
