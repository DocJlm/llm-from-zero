from fetch_primary import batch,save,read,C
import hashlib
targets=[]
for key,repo in [('foley','HunyuanVideo-Foley'),('auk','AuK'),('auk-flash','AuK-Flash')]:
    j=read(C/'hf'/f'{key}-api.json')
    for s in j['siblings']:
        name=s['rfilename']
        if name in ['README.md','LICENSE','NOTICE','config.yaml','config_xl.yaml']:
            targets.append((f'hf/{key}/{name}',f'https://huggingface.co/tencent/{repo}/resolve/{j["sha"]}/{name}'))
for name in ['pan_chart.png','data_pipeline.png','model_arch.png']:
    targets.append((f'foley/assets-lfs/{name}',f'https://media.githubusercontent.com/media/Tencent-Hunyuan/HunyuanVideo-Foley/df7b005b5023df2a9b73e1d66dd51d452799884e/assets/{name}'))
rows=batch(targets);save('acquisition-v2.json',rows)
assert all('error' not in r for r in rows)
checks=[]
for name in ['pan_chart.png','data_pipeline.png','model_arch.png']:
    pointer=(C/'foley/assets'/name).read_text();data=(C/'foley/assets-lfs'/name).read_bytes()
    expected={line.split(' ',1)[0]:line.split(' ',1)[1] for line in pointer.splitlines()}
    assert data.startswith(b'\x89PNG\r\n\x1a\n')
    assert hashlib.sha256(data).hexdigest()==expected['oid'].split(':')[1]
    assert len(data)==int(expected['size'])
    checks.append({'name':name,'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest(),'lfs_pointer_verified':True})
save('lfs-verification.json',checks)
