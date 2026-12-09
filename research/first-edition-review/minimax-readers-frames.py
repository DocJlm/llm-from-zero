"""Exercise the pinned time check and compare the JS reader without model or media inputs."""
import ast
import json
from pathlib import Path
from types import SimpleNamespace
import subprocess
from part17_reader_zip import HERE, ROOT, digest, read, write

BASE=ROOT/".references/minimax-h3-primary-v1"
SRC=BASE/"diffusers/src/diffusers/modular_pipelines/minimax_h3"
JS=ROOT/"docs/.vitepress/theme/utils/h3-frame-grid.mjs"
CODE_SHA={
    "modular_pipeline.py":"9d5284ac8390f97d3e5eb3e0a50eddf25e04e7a12ff7fe063409b3cbd333b0ff",
    "before_denoise.py":"530b007c1d689c3ee1fc1690527f5253522d2da6b44dd326bec99faaf9f72fff",
}


def sections():
    for name,h in CODE_SHA.items():
        assert digest(SRC/name)==h
    geo=ast.parse((SRC/"modular_pipeline.py").read_text("utf8"))
    parts=[n for n in geo.body if isinstance(n,ast.FunctionDef) and
           n.name in ("align_num_frames","video_latent_num_frames")]
    assert [(n.lineno,n.end_lineno) for n in parts]==[(97,113),(116,130)]
    assert all(not n.decorator_list for n in parts)
    layout=ast.parse((SRC/"before_denoise.py").read_text("utf8"))
    cls,=[n for n in layout.body if isinstance(n,ast.ClassDef) and n.name=="MiniMaxH3PrepareLayoutStep"]
    call,=[n for n in cls.body if isinstance(n,ast.FunctionDef) and n.name=="__call__"]
    gate=[n for n in call.body if 395<=n.lineno<=419]
    assert [n.lineno for n in gate]==[395,396,397,400,401,409,416,417]
    assert gate[-1].end_lineno==419
    return compile(ast.Module(body=parts+gate,type_ignores=[]),"<reviewed H3 time gate>","exec")


def audit():
    program=sections()
    index={r["path"]:r["sha256"] for r in read(ROOT/"research/minimax-h3-primary-v1/cache-file-index.json")}
    checks={}
    for path in [BASE/"h3/release-body.txt",BASE/"h3/hf/README.md",BASE/"h3/hf/vae/config.json"]:
        name=path.relative_to(ROOT).as_posix()
        checks[name]=digest(path)
        assert checks[name]==index[name],name
    grid=read(HERE/"h3-duration-grid.json")
    assemblies={r["frames"]:r for r in read(HERE/"h3-duration-grid-chunks.json")["cases"]}
    props=grid["properties"]
    components=SimpleNamespace(**props,fps=24,vae_spatial_compression_ratio=16)
    source="import {framePlan} from './docs/.vitepress/theme/utils/h3-frame-grid.mjs';"+\
           "console.log(JSON.stringify(Array.from({length:400},(_,i)=>framePlan(i+1))))"
    ui=json.loads(subprocess.check_output(["node","--input-type=module","-e",source],cwd=ROOT))
    admitted=[]
    rejects={"short":0,"long":0}
    for r,row in enumerate(ui,1):
        state=SimpleNamespace(num_frames=r)
        warnings=[]
        env=dict(components=components,block_state=state,logger=SimpleNamespace(warning=warnings.append))
        assert r==row["request"]
        try:
            exec(program,env)
        except ValueError as e:
            assert "rounded up to "+str(row["aligned"])+")" in str(e)
            assert row["reason"]==("short" if row["aligned"]<120 else "long")
            assert row["assembly"] is None and not warnings
            rejects[row["reason"]]+=1
        else:
            admitted.append(r)
            assert row["reason"] is None
            assert state.num_frames==row["aligned"] and len(warnings)==int(r!=state.num_frames)
            a=row["assembly"]
            c=assemblies[state.num_frames]
            assert state.num_latent_frames==a["latent"]==c["positions"]
            assert (a["pad"],a["decodeCalls"],a["restored"])==(c["pad"],c["decode_clips"],c["restored"])
        assert row["aligned"]==env["aligned_num_frames"] and row["seconds"]==env["duration"]
    assert len(ui)==400 and admitted==list(range(108,346)) and rejects=={"short":107,"long":55}
    return dict(scope="只执行两个原始几何函数和布局方法第 395 至 419 行，组件属性、状态和日志为替身。比对页面 400 档算术。未调用其他布局步骤、网络或编解码器。",
                files=CODE_SHA,metadata=checks,reader=digest(JS),functions=[[97,113],[116,130]],
                layout=[395,419],accepted=len(admitted),rejected=rejects,compared=len(ui),
                intervals=len(assemblies),input_limits=[1,400])


if __name__=="__main__":
    assert __debug__
    result=audit()
    write(Path(__file__).with_suffix(".json"),result)
    print(result["accepted"],result["rejected"])
