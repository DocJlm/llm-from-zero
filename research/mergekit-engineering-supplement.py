"""Bounded fixed source and official PEFT documentation supplement."""
from pathlib import Path
import ast,hashlib,json,subprocess,urllib.request
from bs4 import BeautifulSoup
R=Path(__file__).resolve().parents[1];C='9eeb539892c6753b032ea164e818b44a8c7a401b';G=R/'.references/mergekit-engineering/git'
items=[]
for name in ['mergekit/architecture/__init__.py','mergekit/evo/helpers.py','mergekit/merge_methods/base.py','mergekit/merge_methods/task_adapter.py','mergekit/io/tasks.py']:
    b=subprocess.check_output(['git','-C',str(G),'show',f'{C}:{name}'])
    p=R/'.references/mergekit-engineering/source'/C/name;p.parent.mkdir(parents=True,exist_ok=True);p.open('xb').write(b)
    items.append({'repo_path':name,'path':p.relative_to(R).as_posix(),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'lines':len(b.decode().splitlines()),'status':'acquired_not_read','definitions':[{'name':n.name,'start':n.lineno,'end':n.end_lineno} for n in ast.walk(ast.parse(b.decode())) if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef,ast.ClassDef))]})
for name,url in [('peft-merging','https://huggingface.co/docs/peft/v0.21.0/developer_guides/model_merging'),('peft-checkpoints','https://huggingface.co/docs/peft/v0.21.0/developer_guides/checkpoint'),('peft-lora','https://huggingface.co/docs/peft/v0.21.0/package_reference/lora')]:
    req=urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0 (read-only source research)'})
    with urllib.request.urlopen(req,timeout=45) as resp:b=resp.read();final=resp.url
    for suffix,data in [('html',b),('txt',BeautifulSoup(b,'html.parser').get_text('\n',strip=True).encode())]:
        p=R/f'.references/mergekit-engineering/{name}.{suffix}';p.open('xb').write(data)
        items.append({'url':url,'final_url':final,'path':p.relative_to(R).as_posix(),'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest(),'status':'acquired_not_read'})
with (R/'research/manifests/mergekit-engineering-supplement.json').open('x',encoding='utf-8') as f:json.dump({'date':'2026-09-20','commit':C,'files':items},f,indent=2)
print(json.dumps([{'file':x['path'],'lines':x.get('lines'),'definitions':x.get('definitions')} for x in items if 'repo_path' in x],indent=2))
