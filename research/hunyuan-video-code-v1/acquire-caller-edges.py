from fetch_primary import *
ids=read(D/'acquisition-source.json')['identities'];targets=[]
for key,names in {'i2v':['hyvideo/diffusion/flow/__init__.py','scripts/run_train_image2video_lora.sh','scripts/run_sample_image2video_dynamic.sh','scripts/run_sample_image2video_stability.sh'],'video15':['hyvideo/commons/__init__.py']}.items():
    for name in names:targets.append((key+'/'+name,'https://raw.githubusercontent.com/'+ids[key]['repo']+'/'+ids[key]['sha']+'/'+name))
save('acquisition-caller-edges.json',batch(targets))
