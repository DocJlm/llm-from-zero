from pathlib import Path
import concurrent.futures,hashlib,json,urllib.request
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;C=R/'.references/hunyuan-mt-code-v1'
def fetch(url):
    op=urllib.request.build_opener(urllib.request.ProxyHandler({'https':'http://127.0.0.1:7897'}))
    with op.open(url,timeout=45) as response:return response.read()
def save(rel,raw,url,**extra):
    p=C/rel;p.parent.mkdir(parents=True,exist_ok=True)
    with p.open('xb') as f:f.write(raw)
    return {'path':p.relative_to(R).as_posix(),'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'url':url,**extra}
def model(name):
    address='https://huggingface.co/api/models/tencent/'+name;raw=fetch(address);meta=json.loads(raw);pin=meta['sha']
    rows=[save('hf/'+name+'/identity.json',raw,address,kind='metadata',commit=pin)]
    siblings={r['rfilename'] for r in meta['siblings']}
    selected=[s for s in ['README.md','config.json','tokenizer_config.json','special_tokens_map.json','chat_template.jinja','generation_config.json'] if s in siblings]
    for s in selected:
        u=f'https://huggingface.co/tencent/{name}/resolve/{pin}/{s}';b=fetch(u);rows.append(save('hf/'+name+'/'+s,b,u,kind='model_text_config',commit=pin))
    print(json.dumps({'model':name,'commit':pin,'files':selected}),flush=True)
    return rows
rows=[]
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
    for r in pool.map(model,['Hy-MT2-1.8B','Hy-MT2-7B','Hy-MT2-30B-A3B']):rows+=r
for s in ['src/transformers/tokenization_utils_base.py','src/transformers/loss/loss_utils.py']:
    u='https://raw.githubusercontent.com/huggingface/transformers/v5.6.0/'+s;rows.append(save('transformers-v5.6.0/'+s,fetch(u),u,kind='library_source',ref='v5.6.0'))
(D/'configs-acquisition.json').write_text(json.dumps({'files':rows,'weights_downloaded':0,'reading_at_acquisition':'not_read'},ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print(json.dumps({'passed':True,'files':len(rows),'weights':0}))
