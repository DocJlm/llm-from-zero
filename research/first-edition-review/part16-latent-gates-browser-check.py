from pathlib import Path
import json,subprocess,sys,hashlib
root=Path.cwd()
out=root/'research/first-edition-review'
scratch=root/'.references/part16-latent-gates-review'
scratch.mkdir(parents=True,exist_ok=True)
cli=['node',sys.argv[1],'-s=part16-latent-gates-review']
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
 from PIL import Image
 r=visit('part16-latent-gates-browser.js')
 with Image.open(root/'docs/public/labs/latent-construction/vq-codes.png') as image:
  h=hashlib.sha256(image.convert('RGB').tobytes()).hexdigest()
  assert [p['width'] for p in r['pages']]==[390,1280] and not r['errors']
  for p in r['pages']:
   pic=p['picture'];assert pic['hash']==h and (pic['width'],pic['height'])==image.size and 0<pic['displayed']<=p['width']
 sha=hashlib.sha256((scratch/'latent-construction.zip').read_bytes()).hexdigest()
 assert sha==json.loads((out/'part16-latent-gates-bundle.json').read_bytes())['sha256']
 r['archive_sha256']=sha
 (out/'part16-latent-gates-browser.json').write_bytes((json.dumps(r,indent=2)+'\n').encode());print(r)
finally:
 subprocess.run([*cli,'close'],capture_output=True,timeout=45)
