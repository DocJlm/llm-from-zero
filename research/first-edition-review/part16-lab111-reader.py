"""Check the signed errors in the browser, replay the small ZIP, and inspect saved reports separately."""
from hashlib import sha256
from importlib import import_module
import itertools
import json
import math
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

common = import_module("part16-lab109-step-reader")
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
LAB = Path("labs/111-flow-matching")
STORY = Path("docs/.vitepress/theme/data/flow-cancellation.json")
ENTRY = import_module("part16-lab110-browser").ENTRY.replace("diffusion-transformer", "flow-matching")
BUNDLE = HERE/"part16-lab111-bundle.json"
PY = [sys.executable, "-B", "-S", "-X", "utf8"]


def download(cli, dest):
    shots = ROOT/"output/playwright/part16-flow-errors"
    shots.mkdir(parents=True, exist_ok=True)
    dest.mkdir(parents=True, exist_ok=True)
    command = ["node",cli,"-s=flow-errors"]
    js = """async page=>{
      const states=[],errors=[];
      page.on('pageerror',e=>errors.push(e.message));
      for (const width of [360,1280]) {
        await page.setViewportSize({width,height:960});
        await page.goto(ENTRY+'#flow-error-sign');
        const box=page.locator('.flow-cancel');
        const z=box.getByRole('combobox',{name:'起点',exact:true});
        const steps=box.getByRole('combobox',{name:'Euler 步数',exact:true});
        await box.scrollIntoViewIfNeeded();
        for (const n of [4,5,8,16,64]) {
          await steps.selectOption(String(n));
          for (let x=-2;x<=2;x+=0.5) {
            await z.selectOption(String(x));
            const view=await box.evaluate(el=>{
              if(document.documentElement.scrollWidth>innerWidth+1||el.scrollWidth>el.clientWidth+1||
                 el.getBoundingClientRect().left<0||el.getBoundingClientRect().right>innerWidth+1)throw Error('overflow');
              const spans=[...el.querySelectorAll('.track')].map(t=>{
                const bar=t.querySelector('i').getBoundingClientRect(),frame=t.getBoundingClientRect();
                return [(bar.left-frame.left)/frame.width,bar.width/frame.width];
              });
              return [[...el.querySelectorAll('b')].map(b=>b.innerText),el.querySelector('.reading strong').innerText,spans];
            });
            states.push([width,n,x,...view]);
            if(n===5&&x===1)await box.screenshot({path:SHOTS+'/errors-'+width+'.png',animations:'disabled'});
          }
        }
        await box.getByRole('button',{name:'复位',exact:true}).click();
        if(await z.inputValue()!=='1'||await steps.inputValue()!=='5')throw Error('reset');
        const [d]=await Promise.all([page.waitForEvent('download'),page.getByRole('link',{name:'下载路径和误差实验',exact:true}).click()]);
        await d.saveAs(DEST+'/'+width+'/flow-errors.zip');
      }
      return {states,errors};
    }""".replace("ENTRY",json.dumps(ENTRY)).replace("DEST",json.dumps(dest.resolve().as_posix())).replace("SHOTS",json.dumps(shots.as_posix()))
    try:
        subprocess.run(command+["open",ENTRY],capture_output=True,check=True,timeout=100)
        proc=subprocess.run(command+["run-code",js],capture_output=True,timeout=300)
        out=proc.stdout.decode("utf8","replace").replace("\r\n","\n")
        if proc.returncode or "### Error" in out or "### Result\n" not in out:
            raise RuntimeError((out+proc.stderr.decode("utf8","replace"))[-2600:])
        result=json.JSONDecoder().raw_decode(out.split("### Result\n",1)[1].lstrip())[0]
    finally:
        subprocess.run(command+["close"],capture_output=True,timeout=60)
    story = common.read(ROOT/STORY)
    widths = (360,1280)
    assert not result["errors"]
    assert [tuple(row[:3]) for row in result["states"]] == list(itertools.product(widths, story["budgets"], story["starts"]))
    records = {(r["steps"],r["start"]):r for r in story["cases"]}
    for width,n,x,numbers,caption,bars in result["states"]:
        row = records[n,x]
        errors = [row[k] for k in ("field","solver","total")]
        values = [("−" if v<0 else "+")+f"{abs(v):.6f}" for v in errors]
        assert numbers == values+[f'{row[k]:.6f}' for k in ("target","biased_target","numerical")]
        assert caption == ("方向相反，部分抵消。" if row["solver"]<0 else "方向相同，偏差叠加。")
        for (left,length),v in zip(bars,errors,strict=True):
            assert abs(left-0.5-min(0,v)/1.6)<0.005 and abs(length-abs(v)/1.6)<0.005
    hashes = {}
    for w in widths:
        assert sha256((dest/str(w)/"flow-errors.zip").read_bytes()).hexdigest()==common.read(BUNDLE)["sha256"]
        hashes[w] = sha256((shots/f"errors-{w}.png").read_bytes()).hexdigest()
    return dict(widths=widths,states=len(result["states"]),values=540,bars=270,reset=True,errors=result["errors"],
                downloads=2,screenshot_sha256=hashes)


def offline(archive):
    with TemporaryDirectory(prefix="flow-errors-") as tmp:
        base = Path(tmp)
        meta = common.unpack(archive, BUNDLE, base)
        def run(script, *args):
            return json.loads(subprocess.check_output(PY+[str(LAB/script),*args],cwd=base))
        def play(*args):
            report=run("a_playground.py",*args)
            assert report["optimizer_updates"]==report["learned_model_runs"]==0 and not report["network_access"]
            return report["result"]
        assert play("pair")["velocity"]==[-2,4,2,-4]
        cosine=[play("pair","--path","cosine","--dt",dt)["local_error_L2"] for dt in ("0.1","0.05")]
        assert abs(cosine[0]-0.0376721)<1e-7 and cosine[1]<cosine[0]
        assert play("gaussian","--nfe","1")["numerical_endpoint"]==[2,-1]
        budget=play("budget","--nfe","16")
        assert [r["steps"] for r in budget["methods"]]==[16,8,4] and budget["total_field_evaluations"]==48
        for row,err in zip(budget["methods"],[0.109313,0.000383421,0.0000893942],strict=True):
            assert math.isclose(row["endpoint_error_L2"],err,rel_tol=1e-5)
        assert math.isclose(play("gaussian","--method","rk4","--nfe","64","--bias","0.2")["solver_error_L2"],2.69e-7,rel_tol=0.005)
        story=run("a_cancellation.py")
        assert story==common.read(base/STORY)
        for row in story["cases"]:
            if row["start"] in (-1,1) and row["steps"] in (5,64):
                calc=play("gaussian","--start",str(row["start"]),"--mean","2","--bias","0.2","--nfe",str(row["steps"]))
                assert abs(calc["numerical_endpoint"][0]-row["numerical"])<2e-14
        return dict(archive=meta,scalar_cases=len(story["cases"]),euler_calls=story["checked_calls"],
                    explicit_scalar_commands=4,cosine_local_errors=cosine,budget_calls=budget["total_field_evaluations"],
                    models_trained=0,identical_cases=True)


def saved():
    def read(*args):
        return json.loads(subprocess.check_output(PY+[str(LAB/"a_read_evidence.py"),*args],cwd=ROOT))
    groups=read()["groups"]
    totals=[sum(x[key] for x in groups) for key in ("cases","recorded_passed","recorded_failed")]
    assert len(groups)==12 and totals==[110,109,1]
    failure,=read("--group","solvers","--failures-only")["saved_failed_cases"]
    assert failure["saved_case"]["passed"] is False
    assert read("--group","likelihood-fp32","--case","1")["saved_case"]["passed"]
    return dict(files=len(groups),cases=totals[0],passed=totals[1],failed=totals[2],
                solver_failure=failure["case_number"],fp32_followup_passed=True,historical_cases_rerun=0)


if __name__=="__main__":
    dest = Path(sys.argv[2])
    proof = dict(production=download(sys.argv[1],dest), reader=offline(dest/"360/flow-errors.zip"), repository=saved())
    (HERE/"part16-lab111-reader.json").write_bytes((json.dumps(proof,indent=2,ensure_ascii=False)+"\n").encode())
    print(proof)
