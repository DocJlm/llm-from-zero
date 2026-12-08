from pathlib import Path
import json,subprocess,sys,hashlib
root=Path.cwd()
out=root/'research/first-edition-review'
scratch=root/'.references/part16-first-review'
scratch.mkdir(parents=True,exist_ok=True)
cli=['node',sys.argv[1],'-s=part16-first-review']
entry='http://127.0.0.1:4267/llm-from-zero/zh-cn/course/16-multimodal/latent-image-generation'
def visit(file):
 subprocess.run([*cli,'open',entry],capture_output=True,check=True,timeout=90)
 code=(out/file).read_text('utf8').replace('ARTIFACT_DIR',json.dumps(scratch.as_posix()))
 proc=subprocess.run([*cli,'run-code',code],capture_output=True,timeout=600)
 stdout=proc.stdout.decode('utf8','replace').replace('\r\n','\n')
 (scratch/(file+'.log')).write_text(stdout,encoding='utf8')
 if proc.returncode or '### Error' in stdout or '### Result\n' not in stdout:raise RuntimeError(stdout[-2600:])
 return json.JSONDecoder().raw_decode(stdout.split('### Result\n')[1].lstrip())[0]
try:
 from itertools import product
 lesson=json.loads((root/'docs/public/labs/first-reconstruction/lesson.json').read_bytes())
 r=visit('part16-first-browser.js')
 expected=set()
 for width,split,variant in product((390,1280),lesson,('mode','draw0','draw1','draw2','draw3')):
  end=len(lesson[split]['rows'])-1
  expected.update((width,split,i,variant) for i in (0,end//2,end))
 observed={(s['width'],s['split'],s['row'],s['variant']) for s in r['results']}
 assert observed==expected and len(r['results'])==len(expected)==90 and not r['errors']
 for s in r['results']:
  g=lesson[s['split']];i=s['row']
  keys=('input','AE-mode','KL-'+s['variant'],'VQ-mode')
  assert len(s['cards'])==4 and len(s['cells'])==3
  for j,(key,c) in enumerate(zip(keys,s['cards'],strict=True)):
   entry=g['images'][key]
   assert c['sha']==entry['slot_sha256'][i],(s['width'],s['split'],i,key)
   if j:
    score=entry['scores'][i]
    lines=[f"全图 {score['full']:.6f}\n细线 {score['stripe']:.6f}",'模板'+('通过' if score['accepted'] else '未通过')]
    assert c['lines']==lines,(c['lines'],lines)
    counts=g['summary'][key];n=counts['rows']
    assert s['cells'][j-1]==[['普通 AE','KL','VQ'][j-1],f"{counts['accepted']} / {n}",f"{counts['detail']} / {n}"]
 sha=hashlib.sha256((scratch/'first-stage-reconstruction.zip').read_bytes()).hexdigest()
 assert sha==json.loads((out/'part16-first-bundle.json').read_bytes())['sha256']
 proof=dict(states=len(expected),verified_canvas_frames=len(expected)*4,widths=[390,1280],splits=list(lesson),rows_per_split=3,
            kl_views=5,verified_count_rows=len(expected)*3,archive_sha256=sha,errors=r['errors'],next_order=1614)
 (out/'part16-first-browser.json').write_bytes((json.dumps(proof,indent=2)+'\n').encode())
 print(proof)
finally:
 subprocess.run([*cli,'close'],capture_output=True,timeout=45)
