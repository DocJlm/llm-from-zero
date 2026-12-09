"""Audit all 4 x 13 states at two widths and re-run the ZIP from a production download."""
from hashlib import sha256
from importlib import import_module
import itertools
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

common=import_module("part16-lab109-step-reader")
browser=import_module("part16-lab110-browser")
HERE=Path(__file__).resolve().parent
LAB=Path("labs/110-diffusion-transformer")
STORY=Path("research/first-edition-review/part16-lab110-resume-lesson.json")
FIELDS=dict(target="目标噪声",loss_hex="损失",gradient="梯度",weights="原始权重",adam="Adam 状态",ema="EMA")
MODES=("fresh_adam","fresh_noise","reset_ema","restore")


def download(cli,dest):
    dest.mkdir(exist_ok=True,parents=True)
    captures=HERE.parents[1]/"output/playwright/part16-dit-resume"
    captures.mkdir(exist_ok=True,parents=True)
    command=["node",cli,"-s=dit-resume"]
    js="""async page=>{
      const states=[],matrices=[],errors=[],clearances=[];
      page.on('pageerror',e=>errors.push(e.message));
      for(const width of [360,1280]){
        await page.setViewportSize({width,height:960});await page.goto(ENTRY+'#dit-checkpoint-replay');
        const box=page.locator('.dit-resume'),mode=box.getByRole('combobox',{name:'恢复方式',exact:true});
        const range=box.getByRole('slider',{name:'查看更新步号',exact:true});
        const prev=box.getByRole('button',{name:'上一步',exact:true});
        const next=box.getByRole('button',{name:'下一步',exact:true});
        await mode.waitFor();await box.scrollIntoViewIfNeeded();
        for(const id of ['fresh_adam','fresh_noise','reset_ema','restore']){
          await mode.selectOption(id);await range.focus();await range.press('Home');
          const labels=await box.locator('[role=cell]').evaluateAll(cells=>cells.map(c=>[c.getAttribute('aria-label'),c.innerText,c.classList.contains('different')]));
          matrices.push([width,id,labels]);
          for(let step=8;step<=20;step++){
            if(step===9)await next.click();
            if(step>9)await range.press('ArrowRight');
            if(await range.inputValue()!==String(step))throw Error('step '+step);
            if(await prev.isDisabled()!==(step===8)||await next.isDisabled()!==(step===20))throw Error('bounds');
            const view=await box.evaluate((el,step)=>{
              const marked=[...el.querySelectorAll('[role=row]')].map(r=>[...r.children].findIndex(c=>c.classList.contains('selected')));
              if(marked.length!==7||marked.some(n=>n!==step-7)||el.querySelectorAll('.selected').length!==7)throw Error('columns');
              if(document.documentElement.scrollWidth>innerWidth+1||el.scrollWidth>el.clientWidth+1||
                 el.getBoundingClientRect().right>innerWidth+1||el.getBoundingClientRect().left<0)throw Error('overflow');
              return [[...el.querySelectorAll('.numbers strong')].map(x=>x.innerText),el.querySelector('.verdict').innerText];
            },step);
            states.push([width,id,step,...view]);
            if(id==='fresh_adam'&&step===8){
              await box.screenshot({path:SHOTS+'/resume-'+width+'.png',animations:'disabled'});
              if(width===360){
                const gap=await box.evaluate(el=>{
                  const note=el.querySelector('.note'),bubble=document.querySelector('.reading-progress');
                  if(!bubble||bubble.getBoundingClientRect().width<1||note.scrollWidth>note.clientWidth+1)throw Error('note geometry');
                  return bubble.getBoundingClientRect().left-note.getBoundingClientRect().right;
                });
                if(gap<0)throw Error('progress overlaps note '+gap);
                clearances.push(gap);
              }
            }
          }
          await prev.click();if(await range.inputValue()!=='19')throw Error('previous');
        }
        await box.getByRole('button',{name:'复位',exact:true}).click();
        if(await mode.inputValue()!=='fresh_adam'||await range.inputValue()!=='8')throw Error('reset');
        await page.getByRole('link',{name:'分批实验',exact:true}).click();
        await page.waitForURL('**#dit-padding');await page.goBack();await page.waitForURL('**#dit-checkpoint-replay');
        const [d]=await Promise.all([page.waitForEvent('download'),page.getByRole('link',{name:'下载第 7 步检查点与四种恢复对照',exact:true}).click()]);
        await d.saveAs(DEST+'/'+width+'/dit-resume.zip');
      }
      return {states,matrices,errors,clearances};
    }""".replace("ENTRY",json.dumps(browser.ENTRY)).replace("SHOTS",json.dumps(captures.resolve().as_posix())).replace("DEST",json.dumps(dest.resolve().as_posix()))
    try:
        subprocess.run(command+["open",browser.ENTRY],capture_output=True,check=True,timeout=100)
        proc=subprocess.run(command+["run-code",js],capture_output=True,timeout=380)
        out=proc.stdout.decode("utf8","replace").replace("\r\n","\n")
        if proc.returncode or "### Error" in out or "### Result\n" not in out:
            raise RuntimeError((out+proc.stderr.decode("utf8","replace"))[-2600:])
        result=json.JSONDecoder().raw_decode(out.split("### Result\n",1)[1].lstrip())[0]
    finally:
        subprocess.run(command+["close"],capture_output=True,timeout=70)
    data=common.read(HERE.parents[1]/STORY)["records"]
    assert not result["errors"] and len(result["clearances"])==1 and result["clearances"][0]>=0
    assert [tuple(v[:3]) for v in result["states"]]==list(itertools.product((360,1280),MODES,range(8,21)))
    assert [tuple(v[:2]) for v in result["matrices"]]==list(itertools.product((360,1280),MODES))
    for width,mode,labels in result["matrices"]:
        expected=[]
        for key,display in FIELDS.items():
            for i,(baseline,actual) in enumerate(zip(data["restore"],data[mode],strict=True),8):
                diff=baseline[key]!=actual[key]
                expected.append([f"第{i}步"+display+("不同" if diff else "相同"),"╱" if diff else "·",diff])
        assert labels==expected
    for width,mode,step,losses,verdict in result["states"]:
        ref,actual=data["restore"][step-8],data[mode][step-8]
        assert losses==[f'{x["loss"]:.9f}' for x in (ref,actual)]
        changed=[name for key,name in FIELDS.items() if ref[key]!=actual[key]]
        expected=f"第 {step} 步，"+("、".join(changed)+"与完整恢复不同。" if changed else "六项都与完整恢复相同。")
        assert verdict==expected,(verdict,expected)
    manifest=common.read(HERE/"part16-lab110-resume-bundle.json")
    screenshots={}
    for width in (360,1280):
        assert sha256((dest/str(width)/"dit-resume.zip").read_bytes()).hexdigest()==manifest["sha256"]
        screenshots[width]=sha256((captures/f"resume-{width}.png").read_bytes()).hexdigest()
    return dict(viewports=[360,1280],states=len(result["states"]),loss_values=208,cell_labels_and_glyphs=624,
                keyboard_limits_buttons_reset=True,chapter_link_and_return=True,downloads=2,
                mobile_note_horizontal_gap_px=result["clearances"][0],
                archive_sha256=manifest["sha256"],screenshot_sha256=screenshots,page_errors=result["errors"])


def verify(archive):
    with TemporaryDirectory(prefix="dit03-") as tmp:
        root=Path(tmp)
        meta=common.unpack(archive,HERE/"part16-lab110-resume-bundle.json",root)
        original=common.read(root/STORY)
        for step in range(8,21):
            saved=json.loads(subprocess.check_output([sys.executable,"-B","-S","-X","utf8",str(LAB/"d_read_traces.py"),
                                                      "--step",str(step)],cwd=root))
            assert saved["new_updates"]==0 and saved["selected"]==step and saved["matched_steps"]==20
            assert saved["first_changes"]==original["divergence"]
        common.run_from(root,LAB/"d_resume_lesson.py","--out","my-replay.json")
        rerun=common.read(root/"my-replay.json")
        assert (root/STORY).read_bytes()==(root/"my-replay.json").read_bytes()
        assert rerun["exact_replay_steps"]==list(range(8,21))
        assert rerun["diagnostic_only_updates"]==52 and rerun["registered_updates"]==0
        return dict(archive=meta,read_only_steps=13,reproduced_branches=4,diagnostic_updates=52,
                    exact_replay=rerun["exact_replay_steps"],identical_results=True,
                    rejected=rerun["rejected"],first_changes=rerun["divergence"])


if __name__=="__main__":
    dest=Path(sys.argv[2])
    proof=dict(production=download(sys.argv[1],dest),reader=verify(dest/"360/dit-resume.zip"))
    (HERE/"part16-lab110-resume-reader.json").write_bytes((json.dumps(proof,indent=2,ensure_ascii=False)+"\n").encode())
    print(proof)
