from pathlib import Path
import importlib.util,urllib.parse
D=Path(__file__).resolve().parent;R=D.parents[1];C=R/'.references/hunyuan-image-primary-v1'
spec=importlib.util.spec_from_file_location('acq',D/'acquire-intake.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
repos=[x['id'] for x in m.read(C/'hf/tencent-image-list.json')]
targets=[('hf/'+repo.split('/')[-1]+'/metadata.json','https://huggingface.co/api/models/'+repo) for repo in repos]
rows=m.batch(targets);m.save('acquisition-hf-metadata.json',{'sources':rows,'scope':'Metadata identity and file paths only; no model weights'})
identities={};targets=[]
for repo in repos:
    folder='hf/'+repo.split('/')[-1];obj=m.read(C/folder/'metadata.json');paths={x['rfilename'] for x in obj['siblings']}
    identities[repo]={'sha':obj['sha'],'files':len(paths),'listed_small_configs':sorted(p for p in paths if p.endswith('.json') and not any(w in p for w in ['tokenizer','index']))}
    for name in ['README.md','config.json','generation_config.json']:
        if name in paths:targets.append((folder+'/'+name,'https://huggingface.co/'+repo+'/resolve/'+obj['sha']+'/'+urllib.parse.quote(name)))
rows=m.batch(targets);m.save('acquisition-hf-cards.json',{'identities':identities,'sources':rows,'weights_downloaded':False,'all_downloads_initially_unread':True})
print(identities)
