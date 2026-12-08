"""Validate the diagnostic tables, figures and ZIP served by the production chapter."""
from pathlib import Path
import hashlib
import json
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
FOLDER = ROOT / ".references/part16-lab109-noise-review"
FOLDER.mkdir(parents=True, exist_ok=True)
NAME = "denoising-diagnostics.zip"
ENTRY = "http://127.0.0.1:4267/llm-from-zero/zh-cn/course/16-multimodal/latent-image-generation"
cli = ["node", sys.argv[1], "-s=denoising-diagnostics-review"]
code = """async page => {
  const results=[],errors=[];
  page.on('pageerror',e=>errors.push(e.message));
  for(const width of [390,1280]){
    await page.setViewportSize({width,height:850});
    await page.goto(ENTRY);
    const panel=page.locator('.denoising-diagnostics');
    await panel.scrollIntoViewIfNeeded();
    for(const split of ['train','dev','combination_holdout']){
      await panel.getByRole('combobox',{name:'数据划分'}).selectOption(split);
      for(const route of ['PIX','AE','KL','VQ']){
        await panel.getByRole('combobox',{name:'表中路线'}).selectOption(route);
        await page.waitForFunction(([s,r])=>{
          const el=document.querySelector('.denoising-diagnostics');
          return el.dataset.split===s && el.dataset.route===r;
        },[split,route]);
        const rows=await panel.locator('tbody tr,tfoot tr').evaluateAll(rs=>rs.map(r=>Array.from(r.cells,x=>x.innerText)));
        const image=await panel.locator('img').evaluate(async im=>{
          await im.decode();
          const bytes=await (await fetch(im.currentSrc)).arrayBuffer();
          const sha=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',bytes)),v=>v.toString(16).padStart(2,'0')).join('');
          return {sha,width:im.naturalWidth,height:im.naturalHeight};
        });
        results.push({width,split,route,rows,image,caption:await panel.locator('caption').innerText()});
      }
    }
    if(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth+1))throw Error('horizontal overflow');
    if(width===390){
      const [d]=await Promise.all([page.waitForEvent('download'),page.getByRole('link',{name:'下载八点去噪诊断实验',exact:true}).click()]);
      await d.saveAs(DEST);
    }
    await page.locator('.pager-link.next').click();
    await page.waitForFunction(()=>document.querySelector('#app')?.__vue_app__?.config.globalProperties.$frontmatter.order===1614);
  }
  return {results,errors};
}""".replace("ENTRY",json.dumps(ENTRY)).replace("DEST",json.dumps((FOLDER/NAME).as_posix()))
try:
    subprocess.run([*cli, "open", ENTRY], capture_output=True, check=True, timeout=120)
    p = subprocess.run([*cli, "run-code", code], capture_output=True, timeout=240)
    stdout = p.stdout.decode("utf8","replace").replace("\r\n","\n")
    if p.returncode or "### Error" in stdout or "### Result\n" not in stdout:
        raise RuntimeError(stdout[-2400:])
    got = json.JSONDecoder().raw_decode(stdout.split("### Result\n",1)[1].lstrip())[0]
    assert not got["errors"] and len(got["results"]) == 24
    labels = {"train":"训练集","dev":"开发集","combination_holdout":"组合留出集"}
    routes = {"PIX":"原图像素","AE":"普通 AE","KL":"KL","VQ":"VQ"}
    seen = set()
    for case in got["results"]:
        split,route = case["split"],case["route"]
        seen.add((case["width"],split,route))
        f = HERE / "part16-conditional-diffusion/evaluation" / f"DE-{route}-101/report.json"
        g = json.loads(f.read_bytes())["results"][split]
        assert case["caption"] == f"{routes[route]} · {labels[split]} {len(g['ids'])} 张图的噪声均方误差"
        keys = ("zero","raw_given","raw_null","ema_given","ema_null")
        rows = [[t, *[f"{v['scores'][k]['mse']:.5f}" for k in keys]] for t,v in g["by_time"].items()]
        rows.append(["八点均值", *[f"{g['mean_over_eight_times'][k]:.5f}" for k in keys]])
        assert case["rows"] == rows
        png = ROOT / "docs/public/labs/denoising-diagnostics" / (split+".png")
        assert case["image"]["sha"] == hashlib.sha256(png.read_bytes()).hexdigest()
        assert case["image"]["width"] > 800 and case["image"]["height"] > 400
    assert len(seen) == 24
    h = hashlib.sha256((FOLDER/NAME).read_bytes()).hexdigest()
    assert h == json.loads((HERE/"part16-lab109-noise-bundle.json").read_bytes())["sha256"]
    proof = dict(widths=[390,1280],states=24,verified_numeric_cells=24*9*5,
                 verified_figures=3,next_order=1614,download_sha256=h,errors=[])
    (HERE/"part16-lab109-noise-browser.json").write_bytes((json.dumps(proof,indent=2)+"\n").encode())
    print(proof)
finally:
    subprocess.run([*cli,"close"],capture_output=True,timeout=45)
