from pathlib import Path
import json,hashlib,difflib
R=Path(__file__).resolve().parents[2]; D=Path(__file__).parent; C=R/'.references/seed-oss-primary-v1'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
old=R/'.references/seed-intake-v1/repos/seed-oss'
files=[p for p in (C/'hf').rglob('*') if p.is_file()]
groups={}
for p in files:groups.setdefault(sha(p),[]).append(str(p.relative_to(R)).replace('\\','/'))
with (D/'duplicate-map.json').open('x',encoding='utf8',newline='\n') as f:json.dump(groups,f,ensure_ascii=False,indent=2)
for name in ['MODEL_CARD.md','LICENSE.txt','config.json','generation_config.json','special_tokens_map.json','chat_template.jinja','tokenizer_config.json','README.md']:
    print('\nFILE',name)
    ps=[p for p in files if p.name==name]
    for p in ps:print(p.parent.name,sha(p),len(p.read_bytes()),len(p.read_text(encoding='utf8').splitlines()))
    if name=='README.md':
        orig=(old/'README.md').read_text(encoding='utf8').splitlines()
        for p in ps:
            print('\nDIFF',p.parent.name)
            print('\n'.join(difflib.unified_diff(orig,p.read_text(encoding='utf8').splitlines(),n=2)))
    if name=='chat_template.jinja':
        a=ps[0]
        for p in ps[1:]:print('\n'.join(difflib.unified_diff(a.read_text(encoding='utf8').splitlines(),p.read_text(encoding='utf8').splitlines(),fromfile=a.parent.name,tofile=p.parent.name,n=2)))
for p in files:
    if p.name=='tokenizer_config.json':
        d=json.loads(p.read_text(encoding='utf8')); print('\nTOKENIZER',p.parent.name)
        print(json.dumps({k:v for k,v in d.items() if k not in ['added_tokens_decoder','chat_template']},ensure_ascii=False,indent=2))
        for key in map(str,range(9)): print(key,d['added_tokens_decoder'][key])
        embedded=d.get('chat_template'); template=(p.parent/'chat_template.jinja').read_text(encoding='utf8')
        print('embedded_template_equal',embedded==template)
        if isinstance(embedded,str) and embedded!=template:print('\n'.join(difflib.unified_diff(embedded.splitlines(),template.splitlines(),fromfile='embedded',tofile='standalone',n=2)))
for p in files:
    if p.name=='model.safetensors.index.json':
        d=json.loads(p.read_text(encoding='utf8')); print('INDEX',p.parent.name,d['metadata'],'parameters_named',len(d['weight_map']),'shards',len(set(d['weight_map'].values())))
        print('first',list(d['weight_map'].items())[:5]);print('last',list(d['weight_map'].items())[-5:])
