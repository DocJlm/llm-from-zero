"""Exercise the production gradient instrument via the installed Playwright CLI."""
from hashlib import sha256
import itertools
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
ENTRY = "http://127.0.0.1:4267/llm-from-zero/zh-cn/course/16-multimodal/diffusion-transformer"
SAVED = HERE/"part16-lab110/probe-v1"


def run(cli,dest):
    command = ["node",cli,"-s=dit-gradient-probe"]
    dest.mkdir(exist_ok=True,parents=True)
    captures = ROOT/"output/playwright/part16-dit-probe"
    captures.mkdir(exist_ok=True,parents=True)
    js = """async page => {
      const errors=[], states=[];
      page.on('pageerror',e=>errors.push(e.message));
      const box=page.locator('.dit-probe');
      const seed=box.getByRole('combobox',{name:'初始化种子'});
      const head=box.getByRole('checkbox',{name:'随机输出头'});
      const mod=box.getByRole('checkbox',{name:'随机块调制'});
      const rows=box.locator('.rows button');
      const dims=async()=>box.evaluate(el=>{
        const rect=el.getBoundingClientRect();
        if(document.documentElement.scrollWidth>innerWidth+1 || rect.right>innerWidth+1 ||
           rect.left<0 || el.scrollWidth>el.clientWidth+1) throw Error('overflow');
        return Math.round(rect.width);
      });
      for(const width of [390,1280]){
        await page.setViewportSize({width,height:900});
        await page.goto(ENTRY+'#dit-initialization-probe');
        await seed.waitFor(); await box.scrollIntoViewIfNeeded();
        if(await page.locator('.dit-lab').count()!==6)throw Error('missing original instruments');
        if(await rows.count()!==3)throw Error('rows');
        await box.locator('summary').click();
        for(const s of ['101','202','303']){
          await seed.selectOption(s);
          for(const h of [false,true])for(const m of [false,true]){
            await head.setChecked(h);
            await mod.setChecked(m);
            for (let i=0;i<3;i++){
              await rows.nth(i).click();
              const values=await box.evaluate(el=>{
                const chosen=el.querySelectorAll('.rows [aria-pressed=true]');
                if(chosen.length!==1)throw Error('selection');
                const dots=Array.from(el.querySelectorAll('.rows button'),b=>{
                  if(b.querySelectorAll('.strip i').length!==54)throw Error('grid');
                  return [b.querySelector('.count').innerText,Array.from(b.querySelectorAll('.live'),c=>c.title)];
                });
                return {
                  dots, selected:chosen[0].getAttribute('aria-label'),
                  names:Array.from(el.querySelectorAll('ol li'),n=>n.innerText),
                  shown:Object.fromEntries(Array.from(el.querySelectorAll('dd'),d=>[d.dataset.name,d.innerText])),
                  reading:el.querySelector('.reading').innerText
                };
              });
              states.push({width,s:Number(s),h,m,i,w:await dims(),...values});
            }
          }
        }
        await box.locator('summary').click();
        await box.getByRole('button',{name:'复位',exact:true}).click();
        if(await seed.inputValue()!=='101'||await head.isChecked()||await mod.isChecked()||
           await rows.nth(0).getAttribute('aria-pressed')!=='true')throw Error('reset');
        await rows.nth(1).focus(); await page.keyboard.press('Enter');
        if(await rows.nth(1).getAttribute('aria-pressed')!=='true')throw Error('keyboard');
        await box.screenshot({path:CAPTURES+'/gradient-'+width+'.png',animations:'disabled'});
        const label=width===390?'下载原始读数与 CPU 复算代码':'下载切块与梯度实验包';
        const [dl]=await Promise.all([page.waitForEvent('download'),page.getByRole('link',{name:label,exact:true}).click()]);
        await dl.saveAs(DEST+'/'+width+'/dit-gradients.zip');
      }
      return {states,errors};
    }"""
    for key,value in (("ENTRY",ENTRY),("CAPTURES",captures.resolve().as_posix()),("DEST",dest.resolve().as_posix())):
        js=js.replace(key,json.dumps(value))
    try:
        subprocess.run(command+["open",ENTRY],capture_output=True,check=True,timeout=90)
        proc = subprocess.run(command+["run-code",js],capture_output=True,timeout=420)
        text = proc.stdout.decode("utf8","replace").replace("\r\n","\n")
        if proc.returncode or "### Error" in text or "### Result\n" not in text:
            raise RuntimeError((text+proc.stderr.decode("utf8","replace"))[-2800:])
        result = json.JSONDecoder().raw_decode(text.split("### Result\n",1)[1].lstrip())[0]
    finally:
        subprocess.run(command+["close"],capture_output=True,timeout=90)
    assert not result["errors"]
    assert len(result["states"])==72
    seen = {(r["width"],r["s"],r["h"],r["m"],r["i"]) for r in result["states"]}
    assert seen==set(itertools.product([390,1280],[101,202,303],[False,True],[False,True],range(3)))
    reference = json.loads((SAVED/"gradients.json").read_bytes())
    samples = {(g["seed"],g["model"]):g for g in reference["records"]}
    for r in result["states"]:
        suffix = {(False,False):"",(True,False):"-random-head",(False,True):"-random-mod",(True,True):"-random-both"}[r["h"],r["m"]]
        recorded = samples[r["s"],"D64-L4-P2"+suffix]["steps"]
        current = recorded[r["i"]]
        assert r["selected"]==f'第{r["i"]+1}轮，{current["nonzero"]}个张量非零'
        assert r["names"]==current["nonzero_names"]
        assert r["reading"]==f'第 {r["i"]+1} 轮 · 已更新 {r["i"]} 次'
        for (count,names),step in zip(r["dots"],recorded,strict=True):
            assert count==f'{step["nonzero"]} / 54' and sorted(names)==sorted(step["nonzero_names"])
        assert set(r["shown"])=={"head","patch","attn_gate","qkv","mlp_gate","mlp"}
        for k,v in r["shown"].items():
            number = current["gradients"][k]
            assert v==("0" if number==0 else format(number,".4e").replace("e-0","e-").replace("e+0","e+")), (number,v)
    bundle = json.loads((HERE/"part16-lab110-bundle.json").read_bytes())
    views = []
    for width in (390,1280):
        file = dest/str(width)/"dit-gradients.zip"
        assert sha256(file.read_bytes()).hexdigest()==bundle["sha256"]
        views.append(dict(width=width,box_widths=sorted({s["w"] for s in result["states"] if s["width"]==width}),
                          capture_sha256=sha256((captures/f"gradient-{width}.png").read_bytes()).hexdigest()))
    proof = dict(views=views,states=72,norm_cells=432,live_tensor_sets=216,expanded_lists=72,
                 downloads=2,zip_sha256=bundle["sha256"],keyboard_and_reset=True,page_errors=result["errors"])
    (HERE/"part16-lab110-browser.json").write_bytes((json.dumps(proof,indent=2)+"\n").encode())
    print(proof)


if __name__=="__main__":
    run(sys.argv[1],Path(sys.argv[2]))
