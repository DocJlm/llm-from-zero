from fetch_primary import *
repos={'video':'Tencent-Hunyuan/HunyuanVideo','video15':'Tencent-Hunyuan/HunyuanVideo-1.5','i2v':'Tencent-Hunyuan/HunyuanVideo-I2V','foley':'Tencent-Hunyuan/HunyuanVideo-Foley','auk':'Tencent-Hunyuan/AuK'}
rows=batch([(key+'/head.json','https://api.github.com/repos/'+repo+'/commits/main') for key,repo in repos.items()])
save('acquisition-heads.json',rows);assert all('error' not in r for r in rows)
identities={key:{'repo':repo,'sha':read(C/key/'head.json')['sha']} for key,repo in repos.items()}
targets=[]
for key,obj in identities.items():
    base='https://raw.githubusercontent.com/'+obj['repo']+'/'+obj['sha']+'/'
    targets.extend([(key+'/tree.json','https://api.github.com/repos/'+obj['repo']+'/git/trees/'+obj['sha']+'?recursive=1'),(key+'/README.md',base+'README.md')])
targets.extend([('papers/video-abs-v6.html','https://arxiv.org/abs/2412.03603v6'),('papers/video-v6.pdf','https://arxiv.org/pdf/2412.03603v6'),('papers/video15-abs-v2.html','https://arxiv.org/abs/2511.18870v2'),('papers/video15-v2.pdf','https://arxiv.org/pdf/2511.18870v2')])
rows+=batch(targets)
save('acquisition-intake.json',{'retrieved_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'identities':identities,'sources':rows,'weights_downloaded':False,'upstream_executed':False,'all_downloads_initially_unread':True})
print(identities)
