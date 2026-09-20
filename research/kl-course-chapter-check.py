"""Run the single complete chapter Python example and audit transfer from saved values."""
import ast
import contextlib
import hashlib
import io
import json
from pathlib import Path
import re
import traceback

ROOT=Path(__file__).resolve().parents[1]
CHAPTER=ROOT/"research/reading/kl-course-1104.md"
REPORT=ROOT/"labs/60-policy-divergence/outputs/cpu-formal-v1/report.json"
OUT=ROOT/"research/reading/kl-course-chapter-check-v1.json"


def sha(b):
    return hashlib.sha256(b).hexdigest()


def printed(x, digits):
    return f"{x:.{digits}f}".replace("-0.","−.").removeprefix("0")


def main():
    if OUT.exists():
        raise FileExistsError(OUT)
    raw=CHAPTER.read_bytes()
    text=raw.decode("utf-8")
    report=json.loads(REPORT.read_text(encoding="utf-8"))
    blocks=re.findall(r"```python\n(.*?)```",text,re.S)
    if len(blocks)!=1:
        raise ValueError("one complete Python block expected")
    result={"schema":"kl-course-chapter-check-v1","chapter_sha256":sha(raw),
            "saved_report_sha256":sha(REPORT.read_bytes()),"code_sha256":sha(blocks[0].encode()),
            "status":"started","autograd_calls":0}
    output=io.StringIO()
    import torch
    original_grad=torch.autograd.grad
    def counted_grad(*args,**kwargs):
        result["autograd_calls"]+=1
        return original_grad(*args,**kwargs)
    torch.autograd.grad=counted_grad
    try:
        with contextlib.redirect_stdout(output):
            exec(compile(blocks[0],str(CHAPTER)+"#python-1","exec"),{})
        rows={}
        for line in output.getvalue().splitlines():
            name,vector=line.split(" [",1)
            rows[name]=ast.literal_eval("["+vector)
        g=report["observations"]["single"]["gradients"]
        matches={"完整KL":"current_full","直接k1":"current_direct_k1",
                 "直接k3":"current_direct_k3","k3补score项":"current_corrected_k3"}
        for name,key in matches.items():
            if any(abs(a-b)>1e-12 for a,b in zip(rows[name],g[key]["gradient"])) or len(rows[name])!=3:
                raise ValueError("chapter code gradient mismatch: "+name)
        if result["autograd_calls"]!=4:
            raise ValueError("unexpected chapter autograd budget")
        transfers=[]
        s=report["observations"]["single"]
        for i,event in enumerate(["A","B","C"]):
            expected=(f'| {event} | {printed(s["probabilities"]["current"][i],1)} | '
                      f'{printed(s["probabilities"]["reference"][i],1)} | '
                      +" | ".join(printed(s["estimates"][name][i],6) for name in ["k1","k2","k3"])+" |")
            if expected not in text:
                raise ValueError("table row mismatch: "+expected)
            transfers.append("estimator-row-"+event)
        for key in ["base","scale_both","scale_reward_only"]:
            if printed(s["reward_objectives"][key]["autograd_objective_value"],10) not in text:
                raise ValueError("reward scaling value mismatch")
            transfers.append("reward-scale-"+key)
        for key in ["episode_sum_mean","whole_token_mean","per_episode_length_mean"]:
            if printed(report["observations"]["layout_before"][key],10) not in text:
                raise ValueError("batch reduction value mismatch")
            transfers.append("batch-reduction-"+key)
        if text.count("<summary>展开解答</summary>")!=6:
            raise ValueError("six answers required")
        result.update(status="passed",code_gradient_rows=rows,stdout=output.getvalue(),
                      numeric_transfers=transfers,answers=6,
                      scope="One code block executed once, 4 autograd calls; saved value transfer, no optimizer/RNG/finite difference.",
                      author_total_autograd_calls_including_two_lab_runs=34)
    except Exception as exc:
        result.update(status="failed",error_type=type(exc).__name__,error=str(exc),
                      stdout=output.getvalue(),traceback=traceback.format_exc())
        raise
    finally:
        torch.autograd.grad=original_grad
        with OUT.open("x",encoding="utf-8",newline="\n") as handle:
            handle.write(json.dumps(result,ensure_ascii=False,indent=2)+"\n")
        print(json.dumps(result,ensure_ascii=False))


if __name__=="__main__":
    main()
