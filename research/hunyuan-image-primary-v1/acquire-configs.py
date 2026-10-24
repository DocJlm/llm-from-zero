from pathlib import Path
import importlib.util,urllib.parse
D=Path(__file__).resolve().parent;R=D.parents[1];C=R/'.references/hunyuan-image-primary-v1'
spec=importlib.util.spec_from_file_location('acq',D/'acquire-intake.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
obj=m.read(C/'hf/HunyuanImage-2.1/metadata.json');targets=[]
for name in ['vae/vae_2_1/config.json','vae/vae_refiner/config.json']:
    assert name in {x['rfilename'] for x in obj['siblings']}
    targets.append(('hf/HunyuanImage-2.1/'+name,'https://huggingface.co/tencent/HunyuanImage-2.1/resolve/'+obj['sha']+'/'+name))
targets.append(('hf/HunyuanDiT-v1.2/metadata.json','https://huggingface.co/api/models/Tencent-Hunyuan/HunyuanDiT-v1.2'))
ids=m.read(D/'acquisition-intake.json')['identities']
for key,names in {'image21':['assets/gsb.png','assets/demo_case5.png','assets/demo_case6.png'],'image30':['assets/gsb_instruct.png']}.items():
    paths={x['path'] for x in m.read(C/key/'tree.json')['tree']}
    for name in names:
        assert name in paths
        targets.append((key+'/'+name,'https://raw.githubusercontent.com/'+ids[key]['repo']+'/'+ids[key]['sha']+'/'+urllib.parse.quote(name)))
rows=m.batch(targets);m.save('acquisition-configs-and-figures.json',{'sources':rows,'reading':'downloaded_not_read_or_viewed','model_weights':0})
obj=m.read(C/'hf/HunyuanDiT-v1.2/metadata.json');paths={x['rfilename'] for x in obj['siblings']}
print({'dit12_revision':obj['sha'],'config_paths':sorted(x for x in paths if x.endswith('.json') and not any(w in x for w in ['tokenizer','index']))})
