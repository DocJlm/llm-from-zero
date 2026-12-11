"""Render the remaining topic SVGs inline and measure text against their original viewBox."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from importlib import import_module
import json
from pathlib import Path
import sys
from xml.etree import ElementTree

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CACHE = ROOT/".references/algo-topic-gallery-20261211"
PREFIX = "docs/public/topic_discussion/"
GROUPS = {"models": ("topic_discussion", "model_architecture", "multimodal"),
          "profiling": ("profiling",), "memory": ("memory_performance_tuning",),
          "inference": ("inference_optimization",)}
COUNTS = {"models":11,"profiling":8,"memory":18,"inference":19}


def build(group, cli):
    sys.path.insert(0, str(HERE))
    sys.path.insert(0, str(ROOT/"research/first-edition-review"))
    figures = import_module("algo-figure-sources-20261211")
    manifest = json.loads(figures.MANIFEST.read_bytes())
    selected = [r for r in manifest["files"] if r["path"].startswith(PREFIX) and
                r["path"].endswith(".svg") and Path(r["path"]).parent.name in GROUPS[group]]
    work = CACHE/group
    work.mkdir(exist_ok=True,parents=True)
    assert len(selected)==len({Path(r["path"]).name for r in selected})==COUNTS[group]
    with ThreadPoolExecutor(max_workers=3) as pool:
        rows=list(pool.map(lambda r:figures.source(r,work,manifest),selected))
    js="""async page => {
      const samples=__INPUT__, dest=__DEST__, rows=[]
      await page.route('**/*',route=>route.abort())
      for(const {name,svg} of samples){
        await page.setContent('<meta charset="utf-8"><style>body{margin:0;background:#fff}svg{display:block}</style>'+svg)
        const node=page.locator('svg').first()
        const data=await node.evaluate(async n=>{
          await document.fonts.ready
          const b=n.viewBox.baseVal
          n.style.width=b.width+'px'
          n.style.height=b.height+'px'
          const labels=[...n.querySelectorAll('text')]
          const beyond=[]
          for(const [i,e] of labels.entries()){
            const rect=e.getBoundingClientRect()
            if(rect.left < -1||rect.right>b.width+1||rect.top < -1||rect.bottom>b.height+1) beyond.push(i)
          }
          return {size:[b.width,b.height],labels:labels.length,beyond}
        })
        const w=Math.min(864,data.size[0]),h=Math.ceil(w*data.size[1]/data.size[0])
        await page.setViewportSize({width:w,height:h})
        await node.evaluate((n,[w,h])=>{n.style.width=w+'px';n.style.height=h+'px'},[w,h])
        await node.screenshot({path:dest+'/'+name+'.png'})
        rows.push({name,...data,preview:[w,h]})
      }
      return {rows}
    }"""
    samples=[dict(name=r["name"],svg=(work/(r["name"]+".svg")).read_text("utf8")) for r in rows]
    script=work/"review.js"
    script.write_text(js.replace("__INPUT__",json.dumps(samples)).replace("__DEST__",json.dumps(work.as_posix())),encoding="utf8")
    checks=import_module("kimi-sparse").exercise(cli,script)["rows"]
    for r, sample, check in zip(rows,samples,checks,strict=True):
        assert check["name"]==r["name"]==sample["name"]
        texts=["".join(e.itertext()) for e in ElementTree.fromstring(sample["svg"]).iter() if e.tag.endswith("}text")]
        assert int(check["labels"])==len(texts)
        r.update(check, rendered_sha256=sha256((work/(r["name"]+".png")).read_bytes()).hexdigest(),
                 text_sha256=sha256("\n".join(texts).encode()).hexdigest())
    (work/"observed.json").write_bytes((json.dumps(rows,indent=2)+"\n").encode())
    print(group,len(rows),sum(len(r["beyond"]) for r in rows),flush=True)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions.")
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("cli")
    p.add_argument("groups",nargs="+",choices=list(GROUPS))
    args=p.parse_args()
    for group in args.groups:
        build(group,args.cli)
