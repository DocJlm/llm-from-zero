"""Check the two viewport layouts against original slot rows and unrounded gallery pixels."""
from collections import Counter
import csv
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
RECORD = HERE / "part16-conditional-diffusion"
ENTRY = "http://127.0.0.1:4267/llm-from-zero/zh-cn/course/16-multimodal/latent-image-generation"


def expected(route, scale, seed):
    samples, galleries, reports = [], [], []
    for steps in (16, 64):
        job = f"S-{route}-101-n{steps}-s{scale}-r{seed}"
        folder = RECORD / "samples" / job
        groups = []
        images = []
        for shard in sorted(folder.glob("c*/slots.jsonl")):
            groups.append([json.loads(line) for line in shard.read_bytes().splitlines()])
            with np.load(shard.parent / "outputs.npz") as raw:
                rgb = np.rint((raw["image"][:4].astype(np.float64) * .5 + .5) * 255).astype(np.uint8)
            images.append(sha256(rgb.transpose(2, 0, 3, 1).tobytes()).hexdigest())
        samples.append(groups)
        galleries.append(images)
        reports.append(json.loads((folder / "report.json").read_bytes()))
    records, combined = [], {k: [Counter() for _ in range(3)] for k in ("all", "seen", "holdout")}
    def table(counters):
        # Order as printed on the page (short only, then long only).
        return [[c[key] for key in ((False,False), (True,False), (False,True), (True,True))] for c in counters]
    for i, (left, right) in enumerate(zip(*samples, strict=True)):
        counters = [Counter() for _ in range(3)]
        for a, b in zip(left, right, strict=True):
            nearest = [bool(r["nearest"] and not r["tied"] and r["nearest"].split("/")[1] == r["requested"]) for r in (a,b)]
            counters[0][tuple(nearest)] += 1
            counters[1][a["accepted"], b["accepted"]] += 1
            counters[2][a["matched"], b["matched"]] += 1
        for scope in ("all", reports[0]["condition_results"][i]["split"]):
            for total, c in zip(combined[scope], counters, strict=True):
                total.update(c)
        quality = []
        for report in reports:
            c = report["condition_results"][i]
            quality.append(f"此请求的 128 张图覆盖 {c['coverage']}/{len(c['support'])} 种目标变体，总变差距离 {c['tv']:.4f}。")
        records.append([[g[i] for g in galleries], quality, 128, table(counters)])
    records.extend([[n, table(combined[scope])] for scope, n in (("all",3072), ("seen",2304), ("holdout",768))])
    return sha256(json.dumps(records, ensure_ascii=False, separators=(",", ":")).encode("utf-8")).hexdigest()


def run(cli, dest):
    command = ["node", cli, "-s=lab109-step-pairs"]
    dest.mkdir(exist_ok=True, parents=True)
    js = """async page => {
      const pairs=[],errors=[];
      page.on('pageerror',e=>errors.push(e.message));
      const table=async panel=>panel.locator('table').evaluate(el=>[
        Number(el.caption.innerText.match(/[0-9,]+/)[0].replaceAll(',','')),
        Array.from(el.tBodies[0].rows,r=>Array.from(r.querySelectorAll('td'),c=>Number(c.innerText)))]);
      for(const width of [390,1280]){
        await page.setViewportSize({width,height:850}); await page.goto(ENTRY);
        const panel=page.locator('.ddim-steps'),choose=name=>panel.getByRole('combobox',{name,exact:true});
        for(const route of ['PIX','AE','KL','VQ'])for(const scale of ['1','3'])for(const seed of ['11','22']){
          await choose('生成路线').selectOption(route);await choose('引导强度').selectOption(scale);await choose('采样种子').selectOption(seed);
          await choose('配对计数范围').selectOption('condition');
          const results=[];
          for(let c=0;c<24;c++){
            const id='c'+Math.floor(c/8)+'s'+Math.floor(c/4)%2+'p'+c%4;
            await choose('请求条件').selectOption(id);
            const images=await panel.locator('img').evaluateAll(async imgs=>Promise.all(imgs.map(async img=>{
              await img.decode(); if(img.naturalWidth!==128||img.naturalHeight!==32)throw Error(img.src);
              const canvas=document.createElement('canvas');canvas.width=128;canvas.height=32;const ctx=canvas.getContext('2d');
              ctx.drawImage(img,0,0);const bytes=ctx.getImageData(0,0,128,32).data;
              const rgb=new Uint8Array(128*32*3);
              for(let k=0;k<rgb.length/3;k++){if(bytes[4*k+3]!==255)throw Error('alpha');rgb.set(bytes.subarray(4*k,4*k+3),3*k);}
              return Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',rgb)),n=>n.toString(16).padStart(2,'0')).join('');
            })));
            results.push([images,await panel.locator('.quality').allInnerTexts(),...await table(panel)]);
          }
          for(const scope of ['all','seen','holdout']){await choose('配对计数范围').selectOption(scope);results.push(await table(panel));}
          const digest=await page.evaluate(async x=>Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(JSON.stringify(x)))),n=>n.toString(16).padStart(2,'0')).join(''),results);
          pairs.push([width,route,Number(scale),Number(seed),digest]);
        }
        if(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth+1))throw Error('horizontal page overflow');
        if(width===390){
          const csvHash=await page.getByRole('link',{name:'两次训练的 1,152 对逐图评分（CSV）',exact:true}).evaluate(async a=>{
            const res=await fetch(a.href); if(!res.ok)throw Error('reconstruction CSV '+res.status);
            return Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',await res.arrayBuffer())),n=>n.toString(16).padStart(2,'0')).join('');
          });
          if(csvHash!==CSV_HASH)throw Error('reconstruction CSV bytes');
          for(const [label,path] of DOWNLOADS){
            const [d]=await Promise.all([page.waitForEvent('download'),page.getByRole('link',{name:label,exact:true}).click()]);
            await d.saveAs(path);
          }
        }
        await page.getByRole('link',{name:'用本实验算一次四格对照',exact:true}).click();
        await page.locator('#ddim-factorial').waitFor();
        const cells=await page.locator('table').filter({hasText:'两个步数增益之差'}).evaluate(t=>
          Array.from(t.tBodies[0].rows,r=>Array.from(r.cells).slice(1,5).map(c=>Number(c.innerText))));
        if(JSON.stringify(cells)!=='[[301,319,534,587],[1,2,1,1]]')throw Error('factorial counts '+JSON.stringify(cells));
        await page.getByRole('link',{name:'查看四格的原图与逐槽配对',exact:true}).click();
        await page.locator('#ddim-paired-steps').waitFor();
        if(!page.url().endsWith('#ddim-paired-steps'))throw Error('return link '+page.url());
      }
      return {pairs,errors};
    }"""
    downloads = [("下载步数配对实验", "ddim-step-pairs.zip"), ("下载条件采样实验", "conditional-ddim.zip")]
    csv_file = HERE.parents[1] / "docs/public/labs/first-reconstruction/seed-101-202.csv"
    csv_sha = sha256(csv_file.read_bytes()).hexdigest()
    with csv_file.open(encoding="utf8", newline="") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 1152
    train = [r for r in rows if r["route"] == "AE" and r["split"] == "train"]
    assert len(train) == 216 and all(r["accepted_101"] == "True" and r["accepted_202"] == "False" for r in train)
    js = js.replace("ENTRY", json.dumps(ENTRY)).replace("CSV_HASH", json.dumps(csv_sha)).replace("DOWNLOADS", json.dumps([(a, (dest / b).resolve().as_posix()) for a,b in downloads], ensure_ascii=False))
    try:
        subprocess.run(command + ["open", ENTRY], capture_output=True, check=True, timeout=100)
        proc = subprocess.run(command + ["run-code", js], capture_output=True, timeout=900)
        out = proc.stdout.decode("utf8","replace").replace("\r\n","\n")
        if proc.returncode or "### Error" in out or "### Result\n" not in out:
            raise RuntimeError(out[-4000:])
        actual = json.JSONDecoder().raw_decode(out.split("### Result\n",1)[1].lstrip())[0]
    finally:
        subprocess.run(command + ["close"], capture_output=True, timeout=70)
    known = {(r,g,s):expected(r,g,s) for r in ("PIX","AE","KL","VQ") for g in (1,3) for s in (11,22)}
    assert not actual["errors"] and len(actual["pairs"]) == 32
    assert {(w,r,g,s) for w,r,g,s,h in actual["pairs"]} == {(w,*k) for w in (390,1280) for k in known}
    for w,r,g,s,h in actual["pairs"]:
        assert h == known[r,g,s], (w,r,g,s,h,known[r,g,s])
    receipts = {}
    for (_, name), manifest in zip(downloads, ("part16-lab109-step-bundle.json","part16-lab109-sample-bundle.json"), strict=True):
        receipts[name] = sha256((dest / name).read_bytes()).hexdigest()
        assert receipts[name] == json.loads((HERE / manifest).read_bytes())["sha256"]
    proof = dict(viewports=[390,1280], configurations=32, condition_views=768, gallery_strips=1536, tables=864,
                 factorial_table_checked_at_both_widths=True, two_way_chapter_links=True, reconstruction_csv_sha256=csv_sha,
                 downloads=receipts, page_errors=actual["errors"])
    (HERE / "part16-lab109-step-browser.json").write_bytes((json.dumps(proof, indent=2) + "\n").encode())
    print(proof)


if __name__ == "__main__":
    run(sys.argv[1], Path(sys.argv[2]))
