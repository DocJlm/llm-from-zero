from pathlib import Path
import ast,hashlib,json,urllib.request
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/minimax-m2-code-v1'
rows=[]
def fetch(name,url):
 p=C/name;assert not p.exists()
 with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'llm-from-zero-primary-reading/1.0'}),timeout=60) as r:b=r.read();status=r.status
 p.write_bytes(b);rows.append({'path':p.relative_to(R).as_posix(),'url':url,'status':status,'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()});return b
meta=json.loads(fetch('transformers-4.57.1-head.json','https://api.github.com/repos/huggingface/transformers/commits/v4.57.1'));rev=meta['sha'];b=fetch('transformers-4.57.1-generic.py',f'https://raw.githubusercontent.com/huggingface/transformers/{rev}/src/transformers/utils/generic.py')
text=b.decode();node=next(n for n in ast.parse(text).body if isinstance(n,ast.FunctionDef) and n.name=='check_model_inputs');snippet='\n'.join(text.splitlines()[node.lineno-1:node.end_lineno])+'\n';(C/'4.57.1-check-model-inputs.py').write_text(snippet,encoding='utf8')
report={'sources':rows,'commit':rev,'date':meta['commit']['committer']['date'],'function_range':[node.lineno,node.end_lineno],'signature':snippet.splitlines()[0],'body_SHA256':hashlib.sha256(snippet.encode()).hexdigest(),'state':'acquired_function_to_read;not_installed_or_executed'};(D/'compat-source.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print(json.dumps({k:v for k,v in report.items() if k!='sources'}))
