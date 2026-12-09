"""Drive both video interactives in a built site and verify RGB by reading the rendered canvas."""
from hashlib import sha256
from importlib import import_module
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

common=import_module("part16-lab109-step-reader")
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
ENTRY=import_module("part16-lab111-reader").ENTRY.replace("/flow-matching","/video-generation")
MANIFEST=HERE/"part16-lab112-bundle.json"
SHOTS=ROOT/"output/playwright/part16-video-motion"
LAB=Path("labs/112-video-generation")
PUBLIC=Path("docs/public/labs/video-motion")


def interact(cli,dest,w):
    command=["node",cli,"-s=motion-"+str(w)]
    SHOTS.mkdir(exist_ok=True,parents=True)
    path=dest/str(w)/"video-motion.zip"
    path.parent.mkdir(exist_ok=True,parents=True)
    js="""async page=>{
      const errors=[],results=[],paired=[];
      page.on('pageerror',e=>errors.push(e.message));
      await page.setViewportSize({width:WIDTH,height:960});
      await page.goto(ENTRY+'#video-observed');
      const motion=page.locator('.motion-results'),split=page.locator('.clip-split');
      const button=(box,name)=>box.getByRole('button',{name,exact:true});
      const pick=name=>motion.getByRole('combobox',{name,exact:true});
      const slider=motion.getByRole('slider',{name:'媒体帧号',exact:true});
      await motion.locator('.strip').waitFor();
      await motion.scrollIntoViewIfNeeded();
      await motion.screenshot({path:SHOTS+'/motion-WIDTH.png',animations:'disabled'});
      await button(motion,'上一帧').click();
      if(await slider.inputValue()!=='0'||!await button(motion,'上一帧').isDisabled())throw Error('previous');
      await button(motion,'下一帧').click();
      if(await slider.inputValue()!=='1')throw Error('next');
      await slider.press('End');
      if(await slider.inputValue()!=='8'||!await button(motion,'下一帧').isDisabled())throw Error('end');
      await button(motion,'从头播放').click();
      await button(motion,'暂停').waitFor();
      await button(motion,'从头播放').waitFor();
      if(await slider.inputValue()!=='8')throw Error('play');
      for (const id of ['left_s1','right_s1','left_s2','right_s2','left_s3','right_s3']){
        await pick('每帧移动').selectOption(id);
        for (const training of [11,29,47]){
          await pick('训练种子').selectOption(String(training));
          for (const sample of [101,103,107,109]){
            await pick('采样种子').selectOption(String(sample));
            const key=[id,training,sample].join('|');
            await motion.locator('.strip[data-selection="'+key+'"]').waitFor();
            const info=await motion.evaluate(async (el,id)=>{
              if(el.scrollWidth>el.clientWidth+1||document.documentElement.scrollWidth>innerWidth+1)throw Error('motion overflow');
              const range=el.querySelector('input[type=range]');
              const clips=[...el.querySelectorAll('canvas')].map(()=>new Uint8Array(9*12288));
              const areas=[];
              for(let n=0;n<9;n++){
                range.value=String(n);
                range.dispatchEvent(new Event('input',{bubbles:true}));
                await Promise.resolve();
                await Promise.resolve();
                const clock=el.querySelector('.stamp').innerText;
                if(!clock.includes((n/4).toFixed(2)+' 秒')||!clock.includes(id.endsWith('3')?'速度外推':'常规测试'))throw Error('clock');
                const labels=[...el.querySelectorAll('.outcome')].map(x=>x.innerText);
                if(n===0&&labels.some(v=>v!=='已知首帧'))throw Error('first frame');
                if(n>0){
                  const x=24+(id.startsWith('left')?-1:1)*Number(id.slice(-1))*n;
                  if(labels[0]!=='x = '+x||labels.slice(1).some(v=>v!=='未检出'))throw Error('location');
                  areas.push([...el.querySelectorAll('small')].slice(1).map(v=>Number(v.innerText.split(' ')[1])));
                }
                for(const [j,canvas] of [...el.querySelectorAll('canvas')].entries()){
                  const rgba=canvas.getContext('2d').getImageData(0,0,64,64).data;
                  let k=n*12288;
                  for(let i=0;i<rgba.length;i+=4){
                    if(rgba[i+3]!==255)throw Error('transparency');
                    clips[j][k++]=rgba[i];clips[j][k++]=rgba[i+1];clips[j][k++]=rgba[i+2];
                  }
                }
              }
              const hashes=await Promise.all(clips.map(async a=>Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',a)),
                                        v=>v.toString(16).padStart(2,'0')).join('')));
              return [hashes,areas];
            },id);
            results.push([key,...info]);
          }
        }
      }
      await button(motion,'复位').click();
      await motion.locator('.strip[data-selection="left_s1|11|101"]').waitFor();
      if(await slider.inputValue()!=='1')throw Error('reset');
      await split.scrollIntoViewIfNeeded();
      const left=split.getByRole('slider',{name:'向左片段帧号',exact:true});
      const right=split.getByRole('slider',{name:'向右片段帧号',exact:true});
      await left.press('Home');
      for(let j=0;j<4;j++)await left.press('ArrowRight');
      if(await right.inputValue()!=='4')throw Error('linked');
      await split.screenshot({path:SHOTS+'/split-WIDTH.png',animations:'disabled'});
      await split.getByRole('checkbox').uncheck();
      await left.press('Home');
      for(let a=0;a<9;a++){
        if(a)await left.press('ArrowRight');
        await right.press('Home');
        for(let b=0;b<9;b++){
          if(b)await right.press('ArrowRight');
          paired.push(await split.evaluate(el=>{
            if(el.scrollWidth>el.clientWidth+1||document.documentElement.scrollWidth>innerWidth+1)throw Error('split overflow');
            return [[...el.querySelectorAll('svg rect:nth-child(2)')].map(t=>Number(t.getAttribute('x'))),
              [...el.querySelectorAll('code')].map(c=>c.innerText),el.querySelector('.check b').innerText];
          }));
        }
      }
      await button(split,'复位').click();
      if(!await split.getByRole('checkbox').isChecked()||await left.inputValue()!=='0'||await right.inputValue()!=='0')throw Error('link reset');
      await page.getByRole('link',{name:'视频实验手册',exact:true}).click();
      await page.waitForURL('**/labs/video-generation#video-reader');
      const [d]=await Promise.all([page.waitForEvent('download'),page.getByRole('link',{name:'下载方块运动实验包',exact:true}).click()]);
      await d.saveAs(DEST);
      await page.getByRole('link',{name:'真实预测和失败原因',exact:true}).click();
      await page.waitForURL('**/course/16-multimodal/video-generation#video-observed');
      return {results,paired,errors};
    }""".replace("WIDTH",str(w)).replace("ENTRY",json.dumps(ENTRY)).replace("SHOTS",json.dumps(SHOTS.as_posix())).replace("DEST",json.dumps(path.resolve().as_posix()))
    try:
        subprocess.run(command+["open",ENTRY],capture_output=True,check=True,timeout=110)
        p=subprocess.run(command+["run-code",js],capture_output=True,timeout=420)
        out=p.stdout.decode("utf8","replace").replace("\r\n","\n")
        if p.returncode or "### Error" in out or "### Result\n" not in out:
            raise RuntimeError((out+p.stderr.decode("utf8","replace"))[-2400:])
        data=json.JSONDecoder().raw_decode(out.split("### Result\n",1)[1].lstrip())[0]
    finally:
        subprocess.run(command+["close"],capture_output=True,timeout=70)
    assert not data["errors"] and len(data["results"])==72 and len(data["paired"])==81
    example=common.read(HERE/"part16-lab112-splits.json")["v1"]["example"]
    for n,(coords,hashes,verdict) in enumerate(data["paired"]):
        a,b=divmod(n,9)
        assert coords==[32-a,24+b] and hashes==[r["frame_sha256"][i][:10] for r,i in zip(example,(a,b),strict=True)]
        assert verdict==("两帧像素完全相同" if a+b==8 else "两帧像素不同")
    records=common.read(ROOT/PUBLIC/"index.json")
    seen=set()
    for key,hashes,areas in data["results"]:
        mode,seed,sample=key.split("|")
        name=records["group"]+"_"+mode
        ids=[f"{arch}-{seed}-{sample}-{name}" for arch in ("independent","coupled")]
        seen.update(ids)
        clips=[records["clips"][k] for k in ids]
        assert hashes==[records["targets"][name],*(r["sha256"] for r in clips)],key
        assert areas==[[r["frames"][j]["area"] for r in clips] for j in range(8)]
    assert seen==set(records["clips"]) and sha256(path.read_bytes()).hexdigest()==common.read(MANIFEST)["sha256"]
    return dict(viewport=w,inputs=72,frames_per_input=9,canvas_rgb_hashes=216,motion_frames=648,
                split_pairs=81,matched_pairs=9,area_values=1152,controls_and_links=True,page_errors=data["errors"],
                screenshots={s:sha256((SHOTS/f"{s}-{w}.png").read_bytes()).hexdigest() for s in ("motion","split")})


def offline(archive):
    with TemporaryDirectory(prefix="motion-reader-") as tmp:
        root=Path(tmp)
        manifest=common.unpack(archive,MANIFEST,root)
        def run(script,*args,packages=False):
            cmd=[sys.executable,"-B","-X","utf8"]+([] if packages else ["-S"])+[str(LAB/script),*args]
            return subprocess.check_output(cmd,cwd=root,timeout=200)
        assert json.loads(run("a_mechanisms.py","--output","my-a"))["groups"]==7
        assert common.read(root/"my-a/report.json")["passed"]
        splits=json.loads(run("b_read_splits.py"))
        assert splits==common.read(HERE/"part16-lab112-splits.json")
        clips=json.loads(run("b_read_motion.py"))
        assert clips["clips"]==144 and clips["future_frames"]==1152 and clips["valid_total"]==clips["successful"]==0
        reruns=[]
        for args in [[],["--condition","x24_y40_teal_right_s3","--train-seed","47","--sample-seed","109"]]:
            reruns.extend(json.loads(line) for line in run("b_replay_motion.py",*args,packages=True).splitlines())
        assert len(reruns)==4 and all(r["identical_rgb"] and r["steps"]==32 for r in reruns)
        changed=next((root/PUBLIC).glob("coupled-*.rgb"))
        buf=changed.read_bytes()
        changed.write_bytes(buf[:-1]+bytes([buf[-1]^1]))
        p=subprocess.run([sys.executable,"-B","-X","utf8","-S",str(LAB/"b_read_motion.py")],cwd=root,capture_output=True)
        assert p.returncode and b"Changed RGB file" in p.stderr
        return dict(package=manifest,mechanisms=7,reconstructed_frames=4680,predictions=144,detected=0,
                    new_predictions=reruns,rejected_changed_rgb=True)


if __name__=="__main__":
    base=Path(sys.argv[2])
    result=dict(views=[interact(sys.argv[1],base,w) for w in (360,1280)],reader=offline(base/"360/video-motion.zip"))
    (HERE/"part16-lab112-reader.json").write_bytes((json.dumps(result,indent=2)+"\n").encode())
    print(result)
