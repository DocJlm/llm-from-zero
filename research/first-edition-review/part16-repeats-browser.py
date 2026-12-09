"""Audit the production training tables directly against the per-image errors."""
from hashlib import sha256
import itertools
import json
import math
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
REC = HERE / "part16-conditional-diffusion"
ENTRY = "http://127.0.0.1:4267/llm-from-zero/zh-cn/course/16-multimodal/latent-image-generation"
SEEDS = (101, 202, 303)
TIMES = ("1", "2", "8", "32", "64", "128", "192", "256")
SIZES = {"train":216, "dev":72, "combination_holdout":96}


def numerical_reference():
    tables = []
    for route in ("PIX","AE","KL","VQ"):
        runs = [json.loads((REC / "evaluation" / f"DE-{route}-{s}" / "report.json").read_bytes())["results"] for s in SEEDS]
        for split, weight, time in itertools.product(SIZES, ("ema","raw"), (*TIMES,"mean")):
            n = SIZES[split]
            rows = []
            for run in runs:
                items = run[split]["by_time"]
                times = TIMES if time == "mean" else [time]
                def per_image(condition):
                    columns = [items[t]["scores"][weight+"_"+condition]["per_image_mse"] for t in times]
                    return [math.fsum(v)/len(times) for v in zip(*columns, strict=True)]
                left, right = per_image("null"), per_image("given")
                assert len(left) == len(right) == n
                rows.append([math.fsum(left)/n, math.fsum(right)/n, (math.fsum(left)-math.fsum(right))/n,
                             sum(a>b for a,b in zip(left,right,strict=True))])
            cols = list(zip(*rows,strict=True))
            rows.append([math.fsum(c)/3 for c in cols])
            rows.append([math.sqrt(((a-b)**2 + (b-c)**2 + (c-a)**2)/6) for a,b,c in cols])
            tables.append([route,split,weight,time,rows])
    return tables


def run(cli, dest):
    command = ["node", cli, "-s=lab109-repeats"]
    dest.mkdir(exist_ok=True, parents=True)
    archive = dest / "training-repeats.zip"
    js = """async page => {
      const errors=[], views=[];
      page.on('pageerror',e=>errors.push(e.message));
      for (const width of [390,1280]){
        await page.setViewportSize({width,height:850}); await page.goto(ENTRY);
        const panel=page.locator('.denoising-repeats');
        const choose=(name,value)=>panel.getByRole('combobox',{name,exact:true}).selectOption(value);
        const states=[];
        for (const route of ['PIX','AE','KL','VQ']){
          await choose('路线',route);
          for (const split of ['train','dev','combination_holdout']){
            await choose('数据划分',split);
            for (const weight of ['ema','raw']){
              await choose('权重',weight);
              for (const time of ['1','2','8','32','64','128','192','256','mean']){
                await choose('加噪时间',time);
                const cells=await panel.locator('table').evaluate((t,caption)=>{
                  if(!t.caption.innerText.includes(caption))throw Error(t.caption.innerText);
                  const rows=[...t.tBodies[0].rows,...t.tFoot.rows];
                  if(rows.map(row=>row.cells[0].innerText).join('/')!=='101/202/303/三次平均/样本标准差')throw Error('row labels');
                  if(document.documentElement.scrollWidth>innerWidth+1)throw Error('page overflow');
                  return rows.map(r=>[...r.cells].slice(1).map(c=>c.innerText));
                },({PIX:'原图像素',AE:'普通 AE',KL:'KL',VQ:'VQ'})[route]+' · '+
                   ({train:'训练集的 216 张图',dev:'开发集的 72 张图',combination_holdout:'组合留出集的 96 张图'})[split]);
                states.push([route,split,weight,time,cells]);
              }
            }
          }
        }
        const grid=await page.locator('table').filter({hasText:'随机数组 303'}).evaluate(t=>
          Array.from(t.tBodies[0].rows,r=>Array.from(r.cells,c=>c.innerText)));
        const paired=await page.locator('table').filter({hasText:'后一批减前一批'}).evaluate(t=>
          Array.from(t.tBodies[0].rows,r=>Array.from(r.cells,c=>Number(c.innerText.replace('−','-')))));
        const generated=await page.locator('table').filter({hasText:'生成张数'}).filter({hasText:'通过且符合请求'}).evaluate(t=>
          Array.from(t.tBodies[0].rows,r=>Array.from(r.cells).slice(1).map(c=>Number(c.innerText.replaceAll(',','')))));
        await page.getByRole('link',{name:'三次训练实验',exact:true}).click();
        await page.waitForURL('**#kl-noise-grid');
        const figure=page.locator('img[src$="/training-repeats/ae-training-errors.png"]');
        await figure.scrollIntoViewIfNeeded();
        const image=await figure.evaluate(async im=>{
          await im.decode(); const res=await fetch(im.currentSrc); if(!res.ok)throw Error(im.currentSrc);
          const bytes=new Uint8Array(await crypto.subtle.digest('SHA-256',await res.arrayBuffer()));
          return [im.naturalWidth,im.naturalHeight,Array.from(bytes,n=>n.toString(16).padStart(2,'0')).join('')];
        });
        if(width===390){
          const [d]=await Promise.all([page.waitForEvent('download'),page.getByRole('link',{name:'下载三次训练与交叉对照实验',exact:true}).click()]);
          await d.saveAs(ARCHIVE);
        }
        await page.getByRole('link',{name:'用本实验算一次四格对照',exact:true}).click();
        await page.locator('#ddim-factorial').waitFor();
        await page.getByRole('link',{name:'查看四格的原图与逐槽配对',exact:true}).click();
        await page.locator('#ddim-paired-steps').waitFor();
        if(!page.url().endsWith('#ddim-paired-steps'))throw Error(page.url());
        views.push({width,states,grid,image,paired,generated});
      }
      return {views,errors};
    }""".replace("ENTRY",json.dumps(ENTRY)).replace("ARCHIVE",json.dumps(archive.resolve().as_posix()))
    try:
        subprocess.run(command+["open",ENTRY],capture_output=True,check=True,timeout=100)
        proc = subprocess.run(command+["run-code",js],capture_output=True,timeout=600)
        out = proc.stdout.decode("utf8","replace").replace("\r\n","\n")
        if proc.returncode or "### Error" in out or "### Result\n" not in out:
            raise RuntimeError(out[-4000:])
        result = json.JSONDecoder().raw_decode(out.split("### Result\n",1)[1].lstrip())[0]
    finally:
        subprocess.run(command+["close"],capture_output=True,timeout=70)
    assert not result["errors"] and [v["width"] for v in result["views"]] == [390,1280]
    reference = numerical_reference()
    figure = HERE.parents[1] / "labs/109-latent-image-generation/results/b-training-repeats-v1/ae-training-errors.png"
    raw = figure.read_bytes()
    expected_image = [int.from_bytes(raw[i:i+4],"big") for i in (16,20)] + [sha256(raw).hexdigest()]
    grid = json.loads((REC / "kl-dev64-grid/grid.json").read_bytes())
    mse = {(c["weights"],c["draw"]):c["scores"]["ema_given"]["mse"] for c in grid["cells"]}
    expected_grid = [[str(w),*(f"{mse[w,d]:.5f}" for d in SEEDS)] for w in SEEDS]
    paired = []
    for seed in SEEDS:
        counts = []
        for sampling in (11,22):
            folder = REC / "samples" / f"S-VQ-{seed}-n16-s1-r{sampling}"
            counts.append(sum(json.loads(row)["matched"] for p in folder.glob("c*/slots.jsonl")
                              for row in p.read_bytes().splitlines()))
        paired.append([seed,*counts,counts[1]-counts[0]])
    totals = []
    for route in ("AE","KL","VQ"):
        receipts = [json.loads(f.read_bytes()) for f in (REC/"sample-checks").glob(f"S-{route}-*.json")]
        assert len(receipts)==24
        totals.append([sum(r[key] for r in receipts) for key in ("slots","accepted","matched")])
    cells = 0
    for view in result["views"]:
        assert view["image"] == expected_image
        assert view["grid"] == expected_grid
        assert view["paired"] == paired
        assert view["generated"] == totals
        for actual, expected in zip(view["states"], reference, strict=True):
            assert actual[:4] == expected[:4]
            for i,(a,b) in enumerate(zip(actual[4], expected[4], strict=True)):
                for j,(shown,x) in enumerate(zip(a,b,strict=True)):
                    digits = 6 if j<3 else (0 if i<3 else 2)
                    assert len(shown.partition(".")[2]) == digits
                    assert abs(float(shown)-x) <= 0.50001*10**-digits, (actual[:4],i,j,shown,x)
                    cells += 1
    assert cells == 8640
    archive_hash = sha256(archive.read_bytes()).hexdigest()
    assert archive_hash == json.loads((HERE / "part16-repeats-bundle.json").read_bytes())["sha256"]
    proof = dict(widths=[390,1280], configurations_per_width=len(reference), numerical_cells=cells,
                 grid_cells_per_width=9, paired_vq=paired, generated=totals, figure=expected_image, two_way_chapter_links=True,
                 archive_sha256=archive_hash, page_errors=result["errors"])
    (HERE / "part16-repeats-browser.json").write_bytes((json.dumps(proof,indent=2)+"\n").encode())
    print(proof)


if __name__ == "__main__":
    run(sys.argv[1],Path(sys.argv[2]))
