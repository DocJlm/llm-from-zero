"""Check the production preview on port 4267. Pass the installed playwright-cli.js path."""
from pathlib import Path
import json,subprocess,sys,hashlib
root=Path.cwd()
out=root/'research/first-edition-review'
scratch=root/'.references/part16-denoising-review'
scratch.mkdir(parents=True,exist_ok=True)
cli=['node',sys.argv[1],'-s=part16-denoising-review']
entry='http://127.0.0.1:4267/llm-from-zero/zh-cn/course/16-multimodal/image-diffusion'
def visit(file):
 subprocess.run([*cli,'open',entry],capture_output=True,check=True,timeout=90)
 code=(out/file).read_text('utf8').replace('ARTIFACT_DIR',json.dumps(scratch.as_posix()))
 proc=subprocess.run([*cli,'run-code',code],capture_output=True,timeout=600)
 stdout=proc.stdout.decode('utf8','replace').replace('\r\n','\n')
 (scratch/(file+'.log')).write_text(stdout,encoding='utf8')
 if proc.returncode or '### Error' in stdout or '### Result\n' not in stdout:raise RuntimeError(stdout[-2600:])
 return json.JSONDecoder().raw_decode(stdout.split('### Result\n')[1].lstrip())[0]
try:
 import numpy as np
 import math
 from PIL import Image
 from itertools import product
 r=visit('part16-denoising-browser.js')
 record=out/'part16-denoising-record'
 lesson=json.loads((record/'lesson.json').read_bytes())
 rows={s['id']:s for s in lesson['samples']}
 assert not r['errors'] and len(r['conditions'])==76
 assert {(c['width'],c['id']) for c in r['conditions']}==set(product([390,1280],rows))
 centers=np.asarray([(x,y) for x in [-1,0,1] for y in [-1,0,1] if (x,y)!=(0,0)])
 for c in r['conditions']:
  id=c['id']; row=rows[id]; points=row['task']=='B1'
  assert c['totals']==f"通过几何判据 {row['valid']} / {row['total']}，覆盖 {row['coverage']} / {8 if points else 30} 个模式，总变差 {row['tv']:.4f}。"
  assert [s['pos'] for s in c['slots']]==([0,71,2047] if points else [0,5,63])
  folder=record/'outcomes'/id
  if not points:
   with Image.open(folder/'first-64.png') as im:assert c['gallery']==list(im.size)
  with np.load(folder/'samples.npz',allow_pickle=False) as src:
   for slot in c['slots']:
    i=slot['pos']; x=src['x0'][i].astype(np.float64)
    if points:
     if np.isfinite(x).all():
      distances=np.linalg.norm(centers-x,axis=1);idx=int(np.argmin(distances))
      expected=f"坐标 ({x[0]:.4f}, {x[1]:.4f})，最近中心 ({centers[idx,0]}, {centers[idx,1]})，距离 {distances[idx]:.4f}。"
     else:expected="此槽没有有限坐标。"
    else:
     gray=np.floor((np.clip(x,-1,1)+1)*127.5+.5).astype(np.uint8)
     assert hashlib.sha256(gray.tobytes()).hexdigest()==slot['hash'],(id,i)
     best=int(src['best_template'][i]); tpl=("横条" if best<15 else "竖条")+f"，起始位置 {best%15}" if best>=0 else '未知'
     def show(key):
      val=float(src[key][i]);return f'{val:.4f}' if math.isfinite(val) else '无有限值'
     expected=f"最佳模板 {tpl}。拟合亮度 {show('amplitude')}，均方根误差 {show('rmse')}，与次优模板的误差差 {show('margin')}。"
    assert slot['detail']==expected,(id,i,slot['detail'],expected)
 assert {(t['width'],t['task'],t['model'],t['split']) for t in r['tables']}==set(product([390,1280],['B1','B2'],['101','202','303'],['dev','test']))
 for t in r['tables']:
  grid=lesson['tasks'][t['task']]['seeds'][t['model']]['grid'][t['split']]
  keys=['zero','raw','EMA']+(['oracle','EMA_to_oracle'] if t['task']=='B1' else [])
  assert t['cells']==[[str(v['time'])]+[format(v[k],'.4f') for k in keys] for v in grid]
 with Image.open(root/'docs/public/labs/learned-denoising/B2-training.png') as im:
  assert all(s['curve']==list(im.size) and s['next'].endswith('/latent-image-generation') for s in r['screens'])
 r['archives']={}
 for name in ['denoising-points','denoising-stripes','cifar-diffusion-assets']:
  raw=(scratch/(name+'.zip')).read_bytes()
  assert raw==(root/'docs/public/labs'/name/(name+'.zip')).read_bytes()
  r['archives'][name]=hashlib.sha256(raw).hexdigest()
 (out/'part16-denoising-browser.json').write_bytes((json.dumps(r,ensure_ascii=False,indent=2)+'\n').encode())
 print(len(r['conditions']),len(r['tables']),r['archives'])
finally:
 subprocess.run([*cli,'close'],capture_output=True,timeout=45)
