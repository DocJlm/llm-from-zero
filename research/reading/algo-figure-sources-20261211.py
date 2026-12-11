"""Verify and render fixed course illustrations without embedding them in the book."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha1,sha256
from importlib import import_module
import json
from pathlib import Path
import sys
from xml.etree import ElementTree

from PIL import Image
import requests

ROOT=Path(__file__).resolve().parents[2]
MANIFEST=ROOT/"research/manifests/datawhalechina--llm-algo-leetcode.json"
TOPICS=("communication_parallel","operator_optimization","backpropagation_training_mechanism")
TENSOR_FIGURES={
    "docs/public/00_Prerequisites/05_tensor_fundamentals_map.svg",
    "docs/public/01_Hardware_Math_and_Systems/02_params_flops_chain.svg",
    "docs/public/01_Hardware_Math_and_Systems/03_gpu_architecture_memory_map.svg",
    "docs/public/01_Hardware_Math_and_Systems/04_attention_kv_cache_map.svg",
}
PROFILE_FIGURES={
    "docs/public/00_Prerequisites/18_memory_object_strategy_map.svg",
    "docs/public/00_Prerequisites/20_profiling_memory_ledger_map.svg",
    "docs/public/01_Hardware_Math_and_Systems/06_vram_zero_map.svg",
}
CACHE_FIGURES={
    "docs/public/01_Hardware_Math_and_Systems/11_kv_cache_growth_map.svg",
    "docs/public/02_PyTorch_Algorithms/41_fp8_kv_quant_flow_cn.svg",
}
INDEX_FIGURES={
    "docs/public/01_Hardware_Math_and_Systems/25_sparse_execution_map.svg",
    "docs/public/02_PyTorch_Algorithms/03_rope_frequency_cn.svg",
    "docs/public/02_PyTorch_Algorithms/03_rope_rotation.svg",
    "docs/public/03_rope_overview_cn.svg",
}
QUANT_FIGURES={
    "docs/public/topic_discussion/quantization/"+name+".svg"
    for name in ("fp8_kv_cache","ptq_qat_timing","quantization_knowledge_map","quantization_objects",
                 "quantization_strategy_map","weight_only_compression")
}
COMPILER_FIGURES={
    "docs/public/topic_discussion/compiler_graph_optimization/"+name+".svg"
    for name in ("backend_constraint_map","compiler_benchmark_decision","divergent_optima_board",
                 "fusion_cost_map","graph_to_backend_chain","lowering_schedule_ladder")
}
SFT_FIGURES={
    "docs/public/topic_discussion/fine_tuning_training/"+name+".svg"
    for name in ("sft_flow_overview","data_alignment","lora_training_control","project_decision")
}
ALIGNMENT_FIGURES={
    "docs/public/02_PyTorch_Algorithms/14_ppo_memory_ledger_cn.svg",
    "docs/public/02_PyTorch_Algorithms/14_rlhf_memory_flow.svg",
    "docs/public/02_PyTorch_Algorithms/14_rlhf_ppo_overview_cn.svg",
    "docs/public/02_PyTorch_Algorithms/15_dpo_loss_flow_cn.svg",
    "docs/public/02_PyTorch_Algorithms/15_dpo_overview_cn.svg",
    "docs/public/topic_discussion/post_training_alignment/alignment_lifecycle.svg",
    "docs/public/topic_discussion/post_training_alignment/dpo_pairwise_objective.svg",
    "docs/public/topic_discussion/post_training_alignment/grpo_groupwise_candidates.svg",
    "docs/public/topic_discussion/post_training_alignment/preference_eval_matrix.svg",
    "docs/public/topic_discussion/post_training_alignment/project_decision_board.svg",
    "docs/public/topic_discussion/post_training_alignment/rlhf_ppo_system_loop.svg",
}


def source(row,cache,manifest):
    name=Path(row["path"]).name
    file=cache/name
    url=f"https://raw.githubusercontent.com/{manifest['repository']}/{manifest['commit']}/{row['path']}"
    if not file.exists():
        response=requests.get(url,timeout=30)
        response.raise_for_status()
        raw=response.content
    else:
        raw=file.read_bytes()
    assert sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()==row["blob_sha"]
    checked=raw
    if row["path"]=="docs/public/topic_discussion/fine_tuning_training/project_decision.svg":
        # Inline HTML keeps the first occurrence. Only the XML validation copy is normalized.
        duplicate=b'y1="0" y1="1"'
        assert raw.count(duplicate)==1
        checked=raw.replace(duplicate,b'y1="0"')
    svg=ElementTree.fromstring(checked)
    for e in svg.iter():
        assert e.tag.split("}")[-1] not in ("script","foreignObject","image","use","iframe","a")
        assert not any(k.lower().startswith("on") or (k.endswith("href") and not v.startswith("#")) for k,v in e.attrib.items())
    assert b"@import" not in raw and b"url(http" not in raw
    file.write_bytes(raw)
    return dict(name=file.stem,path=row["path"],url=url,blob=row["blob_sha"],bytes=len(raw),
                sha256=sha256(raw).hexdigest(),viewbox=svg.attrib["viewBox"])


def render(cache, cli, reading):
    cache.mkdir(exist_ok=True,parents=True)
    manifest=json.loads(MANIFEST.read_bytes())
    sets={"tensor":TENSOR_FIGURES,"profile":PROFILE_FIGURES,"cache":CACHE_FIGURES,
          "index":INDEX_FIGURES,"alignment":ALIGNMENT_FIGURES,"sft":SFT_FIGURES,"quant":QUANT_FIGURES,
          "compiler":COMPILER_FIGURES}
    if reading in sets:
        paths=sets[reading]
        selected=[p for p in manifest["files"] if p["path"] in paths]
        assert {p["path"] for p in selected}==paths
    else:
        selected=[p for p in manifest["files"] if p["path"].startswith("docs/public/topic_discussion/") and
                  p["path"].endswith(".svg") and Path(p["path"]).parent.name in TOPICS]
        assert len(selected)==23
    assert len(selected)==len({p["blob_sha"] for p in selected})
    with ThreadPoolExecutor(max_workers=4) as pool:
        rows=list(pool.map(lambda r:source(r,cache,manifest),selected))
    inputs=[dict(name=r["name"],size=list(map(int,r["viewbox"].split()[-2:])),
                 svg=(cache/(r["name"]+".svg")).read_text("utf8")) for r in rows]
    js="""async page=>{
      const samples=__INPUTS__, dest=__DEST__, result=[]
      await page.route('**/*',route=>route.abort())
      for(const {name,svg,size} of samples){
        await page.setViewportSize({width:size[0],height:size[1]})
        await page.setContent('<meta charset="utf-8"><body style="margin:0;background:white">'+svg+'</body>')
        if(name==='project_decision'){
          const bg=page.locator('linearGradient#bg')
          if(await bg.getAttribute('y1')!=='0'||await bg.getAttribute('y2')!==null)throw Error('gradient attributes')
        }
        await page.locator('svg').screenshot({path:dest+'/'+name+'.png'})
        result.push(name)
      }
      return {result}
    }"""
    script=cache/"render.js"
    script.write_text(js.replace("__INPUTS__",json.dumps(inputs)).replace("__DEST__",json.dumps(cache.as_posix())),encoding="utf8")
    sys.path.insert(0,str(ROOT/"research/first-edition-review"))
    assert import_module("kimi-sparse").exercise(cli,script)["result"]==[r["name"] for r in rows]
    for row in rows:
        file=cache/(row["name"]+".png")
        with Image.open(file) as image:
            row["rendered_size"]=list(image.size)
        assert row["rendered_size"]==[int(x) for x in row["viewbox"].split()[-2:]]
        row["render_sha256"]=sha256(file.read_bytes()).hexdigest()
    (cache/"rendered.json").write_text(json.dumps(rows,ensure_ascii=False,indent=2),"utf8")
    print(len(rows),"original SVGs verified and rendered.")


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions.")
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("cache",type=Path)
    p.add_argument("playwright_cli")
    p.add_argument("--reading",choices=("systems","tensor","profile","cache","index","alignment","sft","quant","compiler"),default="systems")
    args=p.parse_args()
    render(args.cache.resolve(),args.playwright_cli,args.reading)
