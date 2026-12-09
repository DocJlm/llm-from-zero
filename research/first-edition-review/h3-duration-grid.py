"""Recover the integer request intervals of one fixed video layout. No media or model."""
import ast
from collections import Counter
from fractions import Fraction
from pathlib import Path
from part17_reader_zip import ROOT,read,write,digest

RESEARCH=ROOT/"research/minimax-h3-primary-v1"
BASE=ROOT/".references/minimax-h3-primary-v1"
SRC=BASE/"diffusers/src/diffusers/modular_pipelines/minimax_h3"


def audit():
    indexed={r["path"]:r for r in read(RESEARCH/"cache-file-index.json")}
    files=[BASE/"h3/hf/README.md",SRC/"modular_pipeline.py",SRC/"before_denoise.py"]
    checked={}
    for p in files:
        key=p.relative_to(ROOT).as_posix()
        assert digest(p)==indexed[key]["sha256"]
        checked[key]=digest(p)
    card,geometry,layout=[p.read_text("utf8") for p in files]
    assert "| Output duration | 4–15 seconds |" in card and "| Output frame rate | 24 FPS |" in card
    assert "MINIMAX_H3_FPS = 24" in geometry
    assert "duration = aligned_num_frames / components.fps" in layout
    assert "if not components.min_duration <= duration <= components.max_duration:" in layout
    tree=ast.parse(geometry)
    cls,=[x for x in tree.body if isinstance(x,ast.ClassDef) and x.name=="MiniMaxH3ModularPipeline"]
    expected={"min_duration":5.0,"max_duration":15.0,"vae_frames_per_chunk":17,"vae_latents_per_chunk":5}
    found={node.name:ast.literal_eval(node.body[-1].value) for node in cls.body
           if isinstance(node,ast.FunctionDef) and node.name in expected}
    assert expected==found
    assert "while num_frames % frames_per_chunk != latents_per_chunk:" in geometry
    assert "return (num_frames - latents_per_chunk) // frames_per_chunk * latents_per_chunk + 2" in geometry
    # Build the allowed output set first. The previous grid point belongs to the previous cell.
    grid=[f for f in range(5*24,15*24+1) if f%17==5]
    assert grid==list(range(124,346,17))
    inverse={r:f for f in grid for r in range(f-16,f+1)}
    assert sorted(inverse)==list(range(108,346))
    rows=[]
    wrong_if_checked_first=[]
    for request in range(1,401):
        n=(request-5+16)//17
        output=17*n+5
        assert request<=output<request+17 and output%17==5
        accepted=5<=Fraction(output,24)<=15
        assert (output if accepted else None)==inverse.get(request)
        if (120<=request<=360)!=accepted:
            wrong_if_checked_first.append(request)
        rows.append(dict(request=request,aligned=output,accepted=accepted,
                         seconds=str(Fraction(output,24)),video_latents=5*n+2 if accepted else None))
    cases=read(RESEARCH/"duration-entry-check.json")["cases"]
    assert len(cases)==10
    for case in cases:
        row=rows[case["requested_frames"]-1]
        assert row["accepted"]==case["accepted"]
        if row["accepted"]:
            assert row["aligned"]==case["aligned_frames"] and row["video_latents"]==case["video_latents"]
        else:
            assert "rounded up to "+str(row["aligned"])+")" in case["error"]
    assert wrong_if_checked_first==list(range(108,120))+list(range(346,361))
    multiplicities=Counter(f-r for r,f in inverse.items())
    assert multiplicities=={i:14 for i in range(17)}
    aligned_exact=[f//24 for f in grid if f%24==0]
    assert aligned_exact==[8]
    return dict(scope="固定 24 fps 和 17n+5 对齐规则，独立算术枚举请求 1 至 400 帧。只核帧数门槛，实际入口限此前 10 项。未加载框架、权重或生成媒体，未检查其他前端是否裁切。",
                files=checked,prior=digest(RESEARCH/"duration-entry-check.json"),entry_cases=len(cases),
                properties=found,outputs=grid,requested_inclusive=[108,345],admitted=len(inverse),
                exact_integer_seconds=aligned_exact,added_frames_histogram=multiplicities,
                discrepancies_if_checked_before_alignment=wrong_if_checked_first,
                integer_seconds_4_to_15=[rows[n*24-1] for n in range(4,16)],
                intervals=[dict(first=f-16,last=f,output=f,seconds=str(Fraction(f,24)),
                                video_latents=(f-5)//17*5+2) for f in grid])


if __name__=="__main__":
    assert __debug__
    report=audit()
    write(Path(__file__).with_suffix(".json"),report)
    print(report["outputs"],report["exact_integer_seconds"],report["admitted"],report["entry_cases"])
