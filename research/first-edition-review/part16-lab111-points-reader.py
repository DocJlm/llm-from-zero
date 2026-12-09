"""Validate rendered SVG coordinates and metrics at both widths, then recount all downloaded endpoints."""
from hashlib import sha256
from importlib import import_module
import json
import math
import struct
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

common=import_module("part16-lab109-step-reader")
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
PUBLIC=ROOT/"docs/public/labs/flow-points"
ENTRY=import_module("part16-lab111-reader").ENTRY
BUNDLE=HERE/"part16-lab111-points-bundle.json"
LAB=Path("labs/111-flow-matching")
SHOTS=ROOT/"output/playwright/part16-flow-points"
SPLITS=("test","dev")
NAMES={"euler":"Euler","midpoint":"中点法","rk4_3_8":"RK4"}
ROUTES=["M8/linear/full","M8/cosine/full","M8/linear/bridge","G/linear/full","G/cosine/full","G/linear/bridge"]


def inspect(cli,dest,width):
    command=["node",cli,"-s=flow-points-"+str(width)]
    shot=SHOTS/f"points-{width}.png"
    target=dest/str(width)/"flow-points.zip"
    target.parent.mkdir(exist_ok=True,parents=True)
    SHOTS.mkdir(exist_ok=True,parents=True)
    js=r"""async page=>{
      const errors=[],states=[];
      page.on('pageerror',e=>errors.push(e.message));
      await page.setViewportSize({width:WIDTH,height:960});
      await page.goto(ENTRY+'#flow-point-errors');
      const box=page.locator('.flow-points');
      await box.locator('.plots').waitFor();
      await box.scrollIntoViewIfNeeded();
      const route=box.getByRole('combobox',{name:'分布与路径',exact:true});
      const split=box.getByRole('combobox',{name:'集合',exact:true});
      const button=name=>box.getByRole('button',{name,exact:true});
      for(const key of ROUTES){
        await route.selectOption(key);
        for(const part of ['test','dev']){
          await split.selectOption(part);
          await box.locator('.plots[data-key^="'+key+'|'+part+'|"]').waitFor();
          for(const n of [1,4,16,64]){
            await button(String(n)).click();
            for(const [id,title] of Object.entries({euler:'Euler',midpoint:'中点法',rk4_3_8:'RK4'})){
              const b=button(title);
              if(n===1&&id!=='euler'){
                if(!await b.isDisabled())throw Error('budget');
                continue;
              }
              await b.click();
              const view=await box.evaluate(el=>{
                if(document.documentElement.scrollWidth>innerWidth+1||el.scrollWidth>el.clientWidth+1||
                   el.getBoundingClientRect().left<0||el.getBoundingClientRect().right>innerWidth+1)throw Error('overflow');
                const collect=q=>Array.from(el.querySelectorAll(q),t=>t.innerText);
                const fingerprints=Array.from(el.querySelectorAll('.dots'),line=>{
                  const data=line.getAttribute('d');
                  let h=2166136261;
                  for(let j=0;j<data.length;j++)h=Math.imul(h^data.charCodeAt(j),16777619)>>>0;
                  return [h,data.split('M').length-1];
                });
                const pins=Array.from(el.querySelectorAll('.ring'),p=>[+p.getAttribute('cx'),+p.getAttribute('cy')]);
                return [el.querySelector('.plots').getAttribute('data-key'),collect('.scores b'),collect('.worst b'),
                        collect('.name'),fingerprints,pins,collect('[aria-pressed=true]')];
              });
              states.push(view);
            }
          }
        }
      }
      await button('复位').click();
      await box.locator('.plots[data-key="M8/linear/full|test|16|midpoint"]').waitFor();
      await box.screenshot({path:SHOT,animations:'disabled'});
      const [d]=await Promise.all([page.waitForEvent('download'),page.getByRole('link',{name:'下载二维终点和复算脚本',exact:true}).click()]);
      await d.saveAs(DEST);
      await page.getByRole('link',{name:'一步 Euler 的推导',exact:true}).click();
      await page.waitForURL('**#flow-one-step');await page.goBack();await page.waitForURL('**#flow-point-errors');
      return {states,errors};
    }""".replace("WIDTH",str(width)).replace("ENTRY",json.dumps(ENTRY)).replace("ROUTES",json.dumps(ROUTES)).replace(
        "SHOT",json.dumps(shot.as_posix())).replace("DEST",json.dumps(target.resolve().as_posix()))
    try:
        subprocess.run(command+["open",ENTRY],check=True,capture_output=True,timeout=100)
        p=subprocess.run(command+["run-code",js],capture_output=True,timeout=390)
        out=p.stdout.decode("utf8","replace").replace("\r\n","\n")
        if p.returncode or "### Error" in out or "### Result\n" not in out:
            raise RuntimeError((out+p.stderr.decode("utf8","replace"))[-2800:])
        data=json.JSONDecoder().raw_decode(out.split("### Result\n",1)[1].lstrip())[0]
    finally:
        subprocess.run(command+["close"],capture_output=True,timeout=60)
    assert not data["errors"] and len(data["states"])==120
    i=0
    for route in ROUTES:
        for part in SPLITS:
            doc=common.read(PUBLIC/(route.replace("/","--")+"--"+part+".json"))
            def xy(pair):
                return (100+pair[0]*87/doc["extent"],100-pair[1]*87/doc["extent"])
            def fingerprint(points):
                # Match JS toFixed for stored non-tie positions.
                path="".join("M%.3f %.3fh0.01"%xy(point) for point in points)
                h=2166136261
                for c in path.encode():
                    h=((h^c)*16777619)&0xffffffff
                return [h,len(points)]
            for row in doc["rows"]:
                method=NAMES[row["method"]]
                key,scores,worst,titles,clouds,pins,pressed=data["states"][i]
                assert key=="|".join([route,part,str(row["nfe"]),row["method"]])
                assert scores==[f'{row[k]:.6f}' for k in ("mean","maximum","sliced")]
                assert worst==[str(row["worst"])] and titles==[f'{method} · {row["steps"]} 步',"RK4 · 256 步参照"]
                assert clouds==[fingerprint(row["dots"]),fingerprint(doc["baseline"])],(key,clouds)
                assert pressed==[str(row["nfe"]),method]
                for center,k in zip(pins,("actual","fine"),strict=True):
                    assert all(0<v<200 and abs(v-e)<1e-9 for v,e in zip(center,xy(row[k]),strict=True))
                i+=1
    assert sha256(target.read_bytes()).hexdigest()==common.read(BUNDLE)["sha256"]
    return dict(width=width,states=i,scores=3*i,svg_path_fingerprints=i*2,points_per_path=256,pins=2*i,
                invalid_budget_disabled=True,reset_and_anchor=True,page_errors=data["errors"],screenshot=sha256(shot.read_bytes()).hexdigest())


def offline(archive):
    with TemporaryDirectory(prefix="flow-pts-") as tmp:
        root=Path(tmp)
        meta=common.unpack(archive,BUNDLE,root)
        script=root/LAB/"b_read_points.py"
        cmd=[sys.executable,"-B","-S","-X","utf8"]
        reports=[]
        for args in (["--slot","63"],["--slot","63","--method","rk4_3_8"],
                     ["--route","G/linear/full","--method","euler","--nfe","1","--split","dev"]):
            reports.append(json.loads(subprocess.check_output([*cmd,str(script),*args],cwd=root)))
        assert reports[0]["worst_slot"]==reports[1]["worst_slot"]==63
        assert reports[0]["mean_distance"]<reports[1]["mean_distance"]
        assert reports[0]["max_distance"]>reports[1]["max_distance"]
        # The discrete operation is z + (mu - z), with two separately rounded operations.
        def pairs(raw):
            return list(struct.iter_unpack("<dd",raw[10+int.from_bytes(raw[8:10],"little"):]))
        rounding={}
        for split in SPLITS:
            starts=pairs((ROOT/LAB/f"results/materials-first-v1/G/sample-{split}-noise.npy").read_bytes())
            one,=root.glob(f"research/**/oracle-sample-eval--G--linear--full--euler-nfe1/{split}-points.npy")
            actual=pairs(one.read_bytes())
            assert actual==[(x+(1.25-x),y+(-.75-y)) for x,y in starts]
            if split=="dev":
                assert reports[2]["output"]==list(actual[0])
            maximum=max(max(abs(x-1.25),abs(y+.75)) for x,y in actual)
            assert maximum<=math.ulp(8.)
            rounding[split]=dict(samples=len(starts),exact_discrete_match=True,max_coordinate_difference_from_mean=maximum,
                                 differing_coordinates=sum(int(x!=1.25)+int(y!=-.75) for x,y in actual))
        program="""import json,sys
sys.path.insert(0,'labs/111-flow-matching')
import b_read_points as b
rows=[]
for route in b.ROUTES:
 for part in b.COUNTS:
  for nfe in (1,4,16,64):
   for m in (('euler',) if nfe==1 else b.METHODS):
    rows.append(b.compare(route,part,m,nfe,0))
print(json.dumps(rows))
"""
        rows=json.loads(subprocess.check_output(cmd+["-c",program],cwd=root,timeout=400))
        assert len(rows)==120 and sum(r["n"] for r in rows)==307200 and not any(r["new_field_calls"] for r in rows)
        for r in rows:
            _,d,path,interval,_=r["job"].split("/")
            doc=common.read(PUBLIC/("--".join([d,path,interval,r["split"]])+".json"))
            row,=[s for s in doc["rows"] if s["nfe"]==r["nfe"] and s["steps"]==r["steps"]]
            assert row["worst"]==r["worst_slot"] and abs(row["mean"]-r["mean_distance"])<1e-12
            assert abs(row["sliced"]-r["sliced_w2_squared"])<1e-11
        def reject(msg,*args):
            p=subprocess.run([*cmd,str(script),*args],cwd=root,capture_output=True)
            assert p.returncode==2 and msg in p.stderr
        reject(b"One evaluation","--nfe","1")
        reject(b"Slot outside","--slot","4096")
        dest,=root.glob("research/**/oracle-sample-eval--M8--linear--full--midpoint-nfe16/test-points.npy")
        raw=dest.read_bytes()
        dest.write_bytes(raw[:-1]+bytes([raw[-1]^1]))
        reject(b"File identity mismatch")
        return dict(package=meta,recomputed_groups=len(rows),slots=sum(r["n"] for r in rows),new_integrations=0,
                    rejected=["bad_budget","bad_slot","changed_array"],examples=reports,one_step_rounding=rounding)


if __name__=="__main__":
    destination=Path(sys.argv[2])
    result=dict(views=[inspect(sys.argv[1],destination,w) for w in (360,1280)],
                reader=offline(destination/"360/flow-points.zip"))
    (HERE/"part16-lab111-points-reader.json").write_bytes((json.dumps(result,indent=2)+"\n").encode())
    print(result)
