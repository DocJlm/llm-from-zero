from pathlib import Path
import json,subprocess,sys,hashlib
root=Path.cwd()
out=root/'research/first-edition-review'
scratch=root/'.references/part16-c-native-review'
scratch.mkdir(parents=True,exist_ok=True)
cli=['node',sys.argv[1],'-s=part16-c-native-review']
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
 from itertools import product
 r=visit('part16-c-native-browser.js')
 lesson=json.loads((out/'part16-c-native/lesson.json').read_bytes())
 routes=['ddpm1000','ddim100','ddim50']
 labels=['DDPM · 1000 步','DDIM · 100 步','DDIM · 50 步']
 expected={(w,i,k,m) for w,i,k in product([390,1280],range(4),range(7)) for m in (['final'] if k==6 else ['state','clean'])}
 assert len(r['states'])==len(expected)==104
 assert {(s['width'],s['slot'],s['pos'],s['kind']) for s in r['states']}==expected
 for state in r['states']:
  for route,frame in zip(routes,state['frames'],strict=True):
   row=lesson['routes'][route][state['slot']]
   pos=state['pos'];kind=state['kind']
   t=row['times'][pos] if pos<6 else None
   key='final' if pos==6 else kind+'_'+str(t)
   ref=row['frames'][key]
   assert frame['file']==ref['file'] and frame['hash']==ref['pixel_sha256']
   assert frame['caption']==('反向链结束' if pos==6 else '代码时间 '+str(t)+(' 的输入' if kind=='state' else ' 的干净图预测'))
 assert {(n['width'],n['slot']) for n in r['neighbors']}==set(product([390,1280],range(4)))
 for n in r['neighbors']:
  for route,label,cells in zip(routes,labels,n['rows'],strict=True):
   row=lesson['routes'][route][n['slot']]
   assert cells==[label]+[format(row[k]['rms'],'.4f')+'\n'+row[k]['id'] for k in ['pixel','pooled']]
 assert not r['errors'] and all(p['next'].endswith('/latent-image-generation') for p in r['pages'])
 downloaded=scratch/'cifar-native-sampling.zip'
 sha=hashlib.sha256(downloaded.read_bytes()).hexdigest()
 assert sha==json.loads((out/'part16-c-native-bundle.json').read_bytes())['sha256']
 r['archive_sha256']=sha
 (out/'part16-c-native-browser.json').write_bytes((json.dumps(r,ensure_ascii=False,indent=2)+'\n').encode())
 print(len(r['states']),sum(len(s['frames']) for s in r['states']),sha)
finally:
 subprocess.run([*cli,'close'],capture_output=True,timeout=45)
