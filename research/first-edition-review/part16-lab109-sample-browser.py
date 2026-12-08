"""Check both viewport layouts against independent per-slot counts and original image bytes."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys

import numpy as np

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
REC=HERE/"part16-conditional-diffusion"
MATERIAL=ROOT/"labs/109-latent-image-generation/results/materials-first-v1"
FOLDER=ROOT/".references/part16-lab109-sample-review"
FOLDER.mkdir(parents=True,exist_ok=True)
ENTRY="http://127.0.0.1:4267/llm-from-zero/zh-cn/course/16-multimodal/latent-image-generation"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def json_sha(value):
    return sha(json.dumps(value,ensure_ascii=False,separators=(",",":")).encode())


def strip_sha(rgb):
    return sha(rgb.transpose(1,0,2,3).reshape(32,128,3).tobytes())


def expectations():
    source=np.load(MATERIAL/"evaluation-library.npy")
    expected={}
    for route in ("PIX","AE","KL","VQ"):
        for seed in (11,22):
            labels=["训练后，16 步，强度 1","训练后，16 步，强度 3"]
            jobs=[f"S-{route}-101-n16-s{k}-r{seed}" for k in (1,3)]
            if seed==11:
                labels=["初始网络，64 步，强度 1","训练后，64 步，强度 1",*labels]
                jobs=["Z-"+route,f"S-{route}-101-n64-s1-r11",*jobs]
            summary=[]
            images=[[] for _ in range(24)]
            tables=[[] for _ in range(24)]
            for name,label in zip(jobs,labels,strict=True):
                folder=REC/"samples"/name
                all_nearest=0
                report=json.loads((folder/"report.json").read_bytes())
                for i,c in enumerate(report["condition_results"]):
                    condition=c["condition"]
                    entries=[json.loads(b) for b in (folder/condition/"slots.jsonl").read_bytes().splitlines()]
                    closest=sum(bool(r["nearest"]) and not r["tied"] and r["nearest"].split("/")[1]==condition for r in entries)
                    all_nearest+=closest
                    tables[i].append([label,str(closest),str(c["accepted"]),str(c["matched"]),
                                      f"{c['coverage']} / {len(c['support'])}",f"{c['tv']:.4f}"])
                    with np.load(folder/condition/"outputs.npz") as z:
                        px=np.rint((z["image"][:4].astype(np.float64)/2+.5)*255).astype(np.uint8).transpose(0,2,3,1)
                    images[i].append(strip_sha(px))
                summary.append([label,str(all_nearest),str(report["accepted"]),str(report["matched"])])
            for i in range(24):
                key=f"{route}-{seed}-c{i//8}s{i//4%2}p{i%4}"
                expected[key]=json_sha([[strip_sha(source[16*i:16*i+4]),*images[i]],tables[i],summary])
    return expected


def verify(cli_path):
    command=["node",cli_path,"-s=lab109-conditional-sample"]
    dest=FOLDER/"conditional-ddim.zip"
    js="""async page => {
      const results=[],errors=[];
      page.on('pageerror', e => errors.push(e.message));
      for(const width of [390,1280]){
        await page.setViewportSize({width,height:850});await page.goto(ENTRY);
        const panel=page.locator('.conditional-ddim');
        await panel.locator('summary').click();
        const choose=name=>panel.getByRole('combobox',{name});
        for(const route of ['PIX','AE','KL','VQ']){
          await choose('生成路线').selectOption(route);
          for(const seed of ['11','22']){
            await choose('采样种子').selectOption(seed);
            for(let n=0;n<24;n++){
              const id='c'+Math.floor(n/8)+'s'+(Math.floor(n/4)%2)+'p'+(n%4);
              await choose('请求条件').selectOption(id);
              const view=panel.locator('div').first();
              const digest=await view.evaluate(async el=>{
                const hash=async b=>Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',b)),x=>x.toString(16).padStart(2,'0')).join('');
                const imgs=await Promise.all(Array.from(el.querySelectorAll('figure img')).map(async im=>{
                  await im.decode(); if(im.naturalWidth!==128 || im.naturalHeight!==32)throw Error('strip dimensions');
                  const canvas=document.createElement('canvas');canvas.width=128;canvas.height=32;
                  const cx=canvas.getContext('2d');cx.drawImage(im,0,0);
                  const rgba=cx.getImageData(0,0,128,32).data;const rgb=new Uint8Array(128*32*3);
                  for(let j=0;j<4096;j++){if(rgba[j*4+3]!==255)throw Error('alpha');rgb.set(rgba.subarray(j*4,j*4+3),j*3);}
                  return hash(rgb);
                }));
                const tables=Array.from(el.querySelectorAll('table')).map(t=>Array.from(t.tBodies[0].rows,r=>Array.from(r.cells,c=>c.innerText)));
                return hash(new TextEncoder().encode(JSON.stringify([imgs,...tables])));
              });
              results.push([width,route+'-'+seed+'-'+id,digest]);
            }
          }
        }
        if(await page.evaluate(()=>document.documentElement.scrollWidth>innerWidth+1))throw Error('overflow');
        if(width===390){
          const [d]=await Promise.all([page.waitForEvent('download'),page.getByRole('link',{name:'下载条件采样实验',exact:true}).click()]);
          await d.saveAs(DEST);
        }
        await page.locator('.pager-link.next').click();
        await page.waitForFunction(()=>document.querySelector('#app')?.__vue_app__?.config.globalProperties.$frontmatter.order===1614);
      }
      return {results,errors};
    }""".replace("ENTRY",json.dumps(ENTRY)).replace("DEST",json.dumps(dest.as_posix()))
    try:
        subprocess.run([*command,"open",ENTRY],check=True,capture_output=True,timeout=100)
        proc=subprocess.run([*command,"run-code",js],capture_output=True,timeout=600)
        stdout=proc.stdout.decode("utf8","replace").replace("\r\n","\n")
        if proc.returncode or "### Error" in stdout or "### Result\n" not in stdout:
            raise RuntimeError(stdout[-2500:])
        result=json.JSONDecoder().raw_decode(stdout.split("### Result\n",1)[1].lstrip())[0]
        expected=expectations()
        seen=set()
        assert not result["errors"]
        for width,key,h in result["results"]:
            assert h==expected[key],(width,key)
            seen.add((width,key))
        assert len(seen)==len(result["results"])==384
        checksum=sha(dest.read_bytes())
        assert checksum==json.loads((HERE/"part16-lab109-sample-bundle.json").read_bytes())["sha256"]
        proof=dict(states=384,widths=[390,1280],routes=4,conditions=24,sampling_seeds=[11,22],
                   compared_generated_strips=1152,compared_target_strips=384,actual_rgb_images_per_strip=4,
                   verified_condition_table_rows=1152,verified_all_condition_table_rows=1152,
                   errors=[],download_sha256=checksum,next_order=1614)
        (HERE/"part16-lab109-sample-browser.json").write_bytes((json.dumps(proof,indent=2)+"\n").encode())
        print(proof)
    finally:
        subprocess.run([*command,"close"],capture_output=True,timeout=50)


if __name__=="__main__":
    verify(sys.argv[1])
