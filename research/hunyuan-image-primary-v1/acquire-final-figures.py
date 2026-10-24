from pathlib import Path
import importlib.util
D=Path(__file__).resolve().parent;R=D.parents[1];C=R/'.references/hunyuan-image-primary-v1'
spec=importlib.util.spec_from_file_location('acq',D/'acquire-intake.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);targets=[]
for folder,repo,names in [
('HunyuanImage-2.1','tencent/HunyuanImage-2.1',['assets/framework_overall.png','assets/framework_prompt_rewrite.png']),
('HunyuanDiT-v1.2','Tencent-Hunyuan/HunyuanDiT-v1.2',['t2i/clip_text_encoder/config.json','t2i/mt5/config.json','t2i/sdxl-vae-fp16-fix/config.json'])
]:
    obj=m.read(C/'hf'/folder/'metadata.json');paths={x['rfilename'] for x in obj['siblings']}
    for name in names:
        assert name in paths,(folder,name)
        targets.append(('hf/'+folder+'/'+name,'https://huggingface.co/'+repo+'/resolve/'+obj['sha']+'/'+name))
rows=m.batch(targets);m.save('acquisition-final-figures.json',{'sources':rows,'weights':0,'reading':'downloaded_not_read_or_viewed'})
