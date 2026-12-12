"""Verify each corrected setup instruction, scroll endpoint and linked download."""
from importlib import import_module
import json
from pathlib import Path
import re
import sys
from urllib.request import urlopen

from part17_reader_zip import HERE, ROOT, digest, read, write

SCRIPT = HERE/"numpy-cpu-setup-browser.js"
PACK = read(HERE/"numpy-cpu-pack.json")["cases"]


def main(mode,cli,work,folder,port):
    assert mode in ("normal","pages")
    stamp = read(HERE/"numpy-cpu-setup-build.json")
    site = f"http://127.0.0.1:{port}/llm-from-zero/zh-cn/labs/"
    heads = {}
    blocks = {}
    targets = []
    for key,row in PACK.items():
        slug = Path(row["archive"]).parent.name
        slug = re.sub(r"^\d+-","",slug)
        html = folder/"zh-cn/labs"/(slug+".html")
        with urlopen(site+slug,timeout=45) as r:
            assert r.status==200 and r.read()==html.read_bytes()
        heads[key] = digest(html)
        source = (ROOT/"docs/zh-cn/labs"/(slug+".md")).read_text("utf8")
        if key!="198":
            blocks[key], = [s.strip() for _,s in re.findall(r"(?ms)^(~~~|" + chr(96)*3 + r")\w*\n(.*?)^\1\s*$",source)
                             if "torch.arange(3).numpy()" in s]
        targets.append(dict(lab=int(key),slug=slug,filename=Path(row["archive"]).name))
    fn = work/(mode+"-checks.js")
    cfg = dict(mode=mode,site=site,targets=targets,work=work.as_posix())
    fn.write_text(SCRIPT.read_text("utf8").replace("__CONFIG__",json.dumps(cfg)),encoding="utf8")
    data = import_module("kimi-sparse").exercise(cli,fn)
    write(work/(mode+"-audit.json"),data)
    assert not data["errors"],data["errors"][:4]
    assert [str(v["lab"]) for v in data["visits"]]==list(PACK)
    for v in data["visits"]:
        k = str(v["lab"])
        row = PACK[k]
        link = v["link"]
        if k=="122" and mode=="pages":
            assert link.startswith("https://github.com/DocJlm/llm-from-zero/releases/download/") and link.endswith("capability-project-v2.zip")
        else:
            assert link.endswith("/"+row["archive"]),link
            item = work/f"{mode}-{k}.zip"
            assert item.stat().st_size==row["bytes"] and digest(item)==row["sha256"]
            v["download_sha256"] = digest(item)
        if k=="198":
            assert "python -m pip install numpy==2.3.5" in v["block"] and "START.txt" in v["block"]
        else:
            assert v["block"]==blocks[k],(k,v["block"],blocks[k])
        assert [w["viewport"] for w in v["widths"]]==[320,390,1280]
        for w in v["widths"]:
            assert w["visible"] and not w["overflow"] and not w["math"] and abs(w["extra"]-w["right"])<=1,(k,w)
        v["screen_sha256"] = digest(work/f"{mode}-{k}.png")
    data.update(port=port,source=stamp["commit"],pages=heads,script=digest(SCRIPT),driver=digest(Path(__file__)))
    write(HERE/f"numpy-cpu-setup-browser-{mode}.json",data)
    print(mode,[(v["lab"],v["widths"][0]["extra"]) for v in data["visits"]])


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    main(sys.argv[1],sys.argv[2],Path(sys.argv[3]),Path(sys.argv[4]),int(sys.argv[5]))
