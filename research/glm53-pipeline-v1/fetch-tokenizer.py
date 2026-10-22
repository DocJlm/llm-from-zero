from pathlib import Path
import hashlib,json,urllib.request
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
C=R/'.references/glm53-pipeline-v1/tokenizer';C.mkdir(exist_ok=False)
old=R/'.references/glm53-primary-v1/hf/GLM-5.3-Flash'
copied=[]
for name in ['config.json','tokenizer_config.json','processor_config.json','chat_template.jinja']:
 p=old/name
 if p.exists():
  (C/name).write_bytes(p.read_bytes());copied.append({'name':name,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()})
url='https://huggingface.co/zai-org/GLM-5.3-Flash/resolve/46a050bec13002ad29ee795c16e61cf4fa3c4a9c/tokenizer.json'
p=C/'tokenizer.json'
with urllib.request.urlopen(url,timeout=60) as resp,p.open('xb') as out:
 status=resp.status
 while chunk:=resp.read(1024*1024):out.write(chunk)
report={'url':url,'status':status,'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,
 'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'state':'downloaded_not_semantically_read','copied_fixed_files':copied,
 'model_weights_downloaded':False}
(D/'tokenizer-acquisition.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps(report))
