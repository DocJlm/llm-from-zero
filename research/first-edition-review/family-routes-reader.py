"""Exercise the new in-text routes on the locally served production build."""
from pathlib import Path
import json
import subprocess
import sys
from part17_reader_zip import ROOT,HERE,read,write

WORK=ROOT/".references/family-routes-20261209"
URL="http://127.0.0.1:4267/llm-from-zero/zh-cn"
SCRIPT=Path(__file__).with_suffix(".js")
ROUTES=[
    ["papers/seed-coder","labs/stock-infilling"],
    ["papers/seed-diffusion","labs/repair-submissions"],
    ["papers/stable-diffcoder","labs/repair-submissions"],
    ["models/seed-formal-math","labs/proof-contract"],
    ["papers/seed-prover","labs/proof-contract"],
    ["papers/seed-prover-15","labs/proof-contract"],
    ["papers/seedance-evaluation","labs/turning-boat"],
    ["papers/seed-asr","labs/speaker-assignment"],
    ["papers/clasi","labs/stream-tail"],
    ["papers/seed-liveinterpret","labs/stream-tail"],
    ["papers/glm","models/chatglm-glm4"],
    ["papers/cola","course/09-modern-architectures/diffusion-language-models"],
    ["models/seed-continuous","papers/cola"],
]


def browser(width,theme):
    work=WORK/str(width)
    work.mkdir(exist_ok=True,parents=True)
    settings=dict(root=URL,ballots=read(HERE/"family-routes-llama.json")["ballots"],
                  routes=ROUTES,width=width,theme=theme)
    script=work/"flow.js"
    script.write_text(SCRIPT.read_text("utf8").replace("__CONFIG__",json.dumps(settings)),"utf8")
    cmd=["node",sys.argv[1],"-s=route-"+str(width)]
    try:
        subprocess.run(cmd+["open",URL+"/"],check=True,capture_output=True,timeout=120)
        (work/"start.txt").write_bytes(subprocess.check_output(cmd+["--raw","snapshot"],timeout=60))
        r=subprocess.run(cmd+["--raw","run-code","--filename",str(script)],capture_output=True,timeout=240)
        (work/"browser.log").write_bytes(r.stdout+b"\n"+r.stderr)
        if r.returncode or not r.stdout.strip().startswith(b"{"):
            raise RuntimeError((r.stdout+r.stderr).decode("utf8","replace")[:1100])
        report=json.loads(r.stdout)
    finally:
        subprocess.run(cmd+["close"],capture_output=True,timeout=60)
    assert not report["errors"],report["errors"]
    assert len(report["hops"])==15 and len(report["states"])==17
    print(width,len(report["hops"]),len(report["states"]),flush=True)
    return report


if __name__=="__main__":
    assert __debug__
    runs=[browser(w,t) for w,t in [(320,"dark"),(1280,"light")]]
    write(SCRIPT.with_suffix(".json"),dict(build=read(HERE/"family-routes-build.json")["commit"],runs=runs))
