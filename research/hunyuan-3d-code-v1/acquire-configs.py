from fetch_primary import batch,save,read,C
targets=[]
for tag,repo,names in [('2','Hunyuan3D-2',['hunyuan3d-dit-v2-0/config.yaml','hunyuan3d-vae-v2-0-withencoder/config.yaml']),('21','Hunyuan3D-2.1',['hunyuan3d-dit-v2-1/config.yaml','hunyuan3d-vae-v2-1/config.yaml'])]:
    meta=read(C/'hf'/(tag+'-api.json'));sha=meta['sha'];available={r['rfilename'] for r in meta['siblings']}
    for name in names:
        assert name in available
        targets.append(('hf/'+tag+'/'+name,f'https://huggingface.co/tencent/{repo}/resolve/{sha}/{name}'))
rows=batch(targets);save('acquisition-configs-v1.json',rows);assert all('error' not in r for r in rows)
