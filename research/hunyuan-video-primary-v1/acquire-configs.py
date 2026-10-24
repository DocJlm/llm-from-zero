from fetch_primary import *

identities=read(D/'acquisition-hf-cards.json')['identities']
targets=[]
for key,obj in identities.items():
    for name in obj['files']:
        if name.endswith('.json') or name in ['LICENSE','Notice','NOTICE']:
            targets.append((key+'/hf/'+name,'https://huggingface.co/'+obj['repo']+'/resolve/'+obj['sha']+'/'+name))
save('acquisition-configs.json',batch(targets))
