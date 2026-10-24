from pathlib import Path
import importlib.util,json,urllib.parse
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/hunyuan-image-primary-v1'
spec=importlib.util.spec_from_file_location('acq',D/'acquire-intake.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
ids=m.read(D/'acquisition-intake.json')['identities'];targets=[]
files={'dit':['Notice','mllm/README.md'],'image21':['NOTICE','ckpts/checkpoints-download.md','README_CN.md'],'image30':['Hunyuan-Image3.md','README_zh_CN.md']}
for key,names in files.items():
    paths={x['path'] for x in m.read(C/key/'tree.json')['tree']}
    for name in names:
        assert name in paths,(key,name)
        targets.append((key+'/'+name,'https://raw.githubusercontent.com/'+ids[key]['repo']+'/'+ids[key]['sha']+'/'+urllib.parse.quote(name)))
targets.extend([('hf/tencent-image-list.json','https://huggingface.co/api/models?author=tencent&search=HunyuanImage&limit=100'),('official/image-page.html','https://hunyuan.tencent.com/image/en?tabIndex=0')])
rows=m.batch(targets);m.save('acquisition-supplements.json',{'sources':rows,'all_downloads_initially_unread':True,'upstream_executed':False})
models=m.read(C/'hf/tencent-image-list.json')
print({'official_HF_models':[x.get('id') for x in models]})
