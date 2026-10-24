from pathlib import Path
import urllib.request,json,hashlib,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/hunyuan-vision-ocr-primary-v1'
ocr=json.loads((D/'acquisition-intake.json').read_bytes())['identities']['ocr'];hf=json.loads((D/'acquisition-hf.json').read_bytes())['sha'];rows=[]
targets=[('papers/ocr10-v2.pdf','https://arxiv.org/pdf/2511.19575v2'),('ocr/assets/HyOCR_1_5_teaser.media.png','https://media.githubusercontent.com/media/'+ocr['repo']+'/'+ocr['sha']+'/assets/HyOCR_1_5_teaser.png'),('hf/dflash/README.md','https://huggingface.co/tencent/HunyuanOCR/resolve/'+hf+'/dflash/README.md')]
for name,url in targets:
 p=C/name;assert not p.exists()
 try:
  with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'llm-from-zero-primary-reading/1.0','Accept-Encoding':'identity'}),timeout=60) as res:data=res.read(64*1024*1024+1);status=res.status;final=res.url;mime=res.headers.get('Content-Type')
  assert len(data)<=64*1024*1024,'Source exceeds64MiB safety bound'
  if name.endswith('.pdf'):assert data.startswith(b'%PDF'),'Not PDF'
  if '.media.png' in name:assert hashlib.sha256(data).hexdigest()=='ec7042ae514e22c3b422ba7ad960b61e2ea3a585c6559ed2259b22de2302874f' and len(data)==1713948
  p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data);rows.append({'path':p.relative_to(R).as_posix(),'url':url,'final_url':final,'status':status,'content_type':mime,'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest(),'reading':'not_read'})
 except Exception as e:rows.append({'path':p.relative_to(R).as_posix(),'url':url,'error_type':type(e).__name__,'error':str(e),'reading':'fetch_failed'})
 print({k:v for k,v in rows[-1].items() if k not in ['url','final_url','content_type']},flush=True)
with (D/'acquisition-supplements.json').open('x',encoding='utf8') as f:json.dump({'sources':rows,'old_OCR10_attempt':'Original bounded32MiB fetch failed with empty AssertionError text; no partial file was written. This attempt permits64MiB for the public paper.','weights_downloaded':False},f,ensure_ascii=False,indent=2);f.write('\n')
for name in ['ocr10-v2','ocr15-v3']:
 p=C/'papers'/(name+'.pdf');out=C/'papers'/(name+'.layout.txt');assert p.is_file() and not out.exists();subprocess.run(['pdftotext','-layout',str(p),str(out)],check=True)
 pages=out.read_text(encoding='utf8').split('\f');pages=pages[:-1] if not pages[-1].strip() else pages;folder=C/'papers'/(name+'-pages');folder.mkdir(exist_ok=False)
 for i,s in enumerate(pages,1):(folder/f'{i:03d}.txt').write_text(s,encoding='utf8',newline='\n')
 print({'paper':name,'pages':len(pages),'text_chars':sum(map(len,pages)),'text_extracted_not_yet_read':True})
