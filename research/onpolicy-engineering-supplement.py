"""Acquire bounded, fixed source supplement; do not import upstream code."""
from pathlib import Path
import ast, hashlib, json, subprocess, urllib.request
from bs4 import BeautifulSoup
ROOT=Path(__file__).resolve().parents[1]
C='1e53aa3d1cdd6389b3290c2574641eccc0503242'
G=ROOT/'.references/onpolicy-engineering/cookbook-git'
items=[]
for name in ['tinker_cookbook/rl/metrics.py','tinker_cookbook/supervised/common.py']:
    data=subprocess.check_output(['git','-C',str(G),'show',f'{C}:{name}'])
    p=ROOT/'.references/onpolicy-engineering/cookbook-source'/C/name
    p.parent.mkdir(parents=True,exist_ok=True)
    p.open('xb').write(data)
    items.append({'repo_path':name,'path':p.relative_to(ROOT).as_posix(),'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest(),'lines':len(data.decode().splitlines()),'definitions':[{'name':n.name,'start':n.lineno,'end':n.end_lineno} for n in ast.walk(ast.parse(data.decode())) if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef,ast.ClassDef))]})
url='https://tinker-docs.thinkingmachines.ai/tinker/losses/'
req=urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0 (source research; no API calls)'})
with urllib.request.urlopen(req,timeout=45) as r: data=r.read(); final=r.url
for suffix,blob in [('html',data),('txt',BeautifulSoup(data,'html.parser').get_text('\n',strip=True).encode())]:
    p=ROOT/f'.references/onpolicy-engineering/losses-2026-09-20.{suffix}'
    p.open('xb').write(blob)
    items.append({'url':url,'final_url':final,'path':p.relative_to(ROOT).as_posix(),'sha256':hashlib.sha256(blob).hexdigest(),'bytes':len(blob)})
out=ROOT/'research/manifests/onpolicy-engineering-supplement.json'
with out.open('x',encoding='utf-8') as f:json.dump({'commit':C,'status':'acquired not yet read','files':items},f,ensure_ascii=False,indent=2)
print(json.dumps(items,ensure_ascii=False))
