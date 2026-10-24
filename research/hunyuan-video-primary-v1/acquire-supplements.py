from fetch_primary import *
intake=read(D/'acquisition-intake.json');targets=[]
for key,names in {'video':['LICENSE.txt','Notice','ckpts/README.md'],'i2v':['LICENSE.txt','Notice','ckpts/README.md','hyvideo/hyvae_extract/README.md'],'video15':['LICENSE','NOTICE','checkpoints-download.md','assets/step_distillation_comparison.md']}.items():
 obj=intake['identities'][key];base='https://raw.githubusercontent.com/'+obj['repo']+'/'+obj['sha']+'/'
 for name in names:targets.append((key+'/'+name,base+name))
targets += [(key+'/hf-api.json','https://huggingface.co/api/models/tencent/'+repo) for key,repo in [('video','HunyuanVideo'),('i2v','HunyuanVideo-I2V'),('video15','HunyuanVideo-1.5')]]
rows=batch(targets);save('acquisition-supplements.json',rows)
cards=[];identities={}
for key in ['video','i2v','video15']:
 p=C/key/'hf-api.json'
 if not p.exists():continue
 obj=read(p);identities[key]={'repo':obj['id'],'sha':obj['sha'],'files':[x['rfilename'] for x in obj.get('siblings',[])]}
 for name in ['README.md']:
  if name in identities[key]['files']:cards.append((key+'/hf/'+name,'https://huggingface.co/'+obj['id']+'/resolve/'+obj['sha']+'/'+name))
rows2=batch(cards);save('acquisition-hf-cards.json',{'identities':identities,'sources':rows2,'weights_downloaded':False});print({k:{a:b for a,b in v.items() if a!='files'} for k,v in identities.items()})
