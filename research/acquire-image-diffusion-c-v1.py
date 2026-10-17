"""Acquire selected fixed code/configuration and one wheel; never model/data weights."""
from pathlib import Path,PurePosixPath
from datetime import datetime,timezone
import urllib.request,json,hashlib,zipfile

ROOT=Path(__file__).resolve().parents[1]
CACHE=ROOT/'.references/multimodal-image-diffusion/c-open-v1'
CACHE.mkdir(parents=True,exist_ok=False)
rows=[]
def get(url,name):
    request=urllib.request.Request(url,headers={'User-Agent':'llm-from-zero-source-research'})
    with urllib.request.urlopen(request,timeout=40) as r:data=r.read();final=r.url
    p=CACHE/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data)
    row={'path':p.relative_to(ROOT).as_posix(),'url':url,'final_url':final,'bytes':len(data),
         'sha256':hashlib.sha256(data).hexdigest()}
    if not name.endswith('.whl'):row['lines']=len(data.decode('utf-8').splitlines())
    rows.append(row);return data,row
def getjson(url,name):return json.loads(get(url,name)[0])

manifest={'started_at':datetime.now(timezone.utc).isoformat(),'completed':False,'files':rows,
          'weights_or_datasets_downloaded':False,'full_reading_claimed':False}
path=ROOT/'research/manifests/multimodal-image-diffusion-c-open-v1.json'
try:
    commit=getjson('https://api.github.com/repos/huggingface/diffusers/commits/v0.35.2','diffusers-commit.json')
    sha=commit['sha'];assert sha=='b71269675ec1b85193107a691dd35c308e46f0a5'
    tree=getjson(f'https://api.github.com/repos/huggingface/diffusers/git/trees/{sha}?recursive=1','diffusers-tree.json')
    assert not tree['truncated'];blobs={r['path']:r for r in tree['tree'] if r['type']=='blob'}
    sourcepaths=['LICENSE','setup.py','src/diffusers/pipelines/ddpm/pipeline_ddpm.py',
        'src/diffusers/pipelines/ddim/pipeline_ddim.py','src/diffusers/schedulers/scheduling_ddpm.py',
        'src/diffusers/schedulers/scheduling_ddim.py','src/diffusers/models/unets/unet_2d.py',
        'src/diffusers/models/unets/unet_2d_blocks.py','src/diffusers/models/resnet.py',
        'src/diffusers/models/embeddings.py','src/diffusers/models/attention_processor.py',
        'src/diffusers/training_utils.py','src/diffusers/utils/torch_utils.py',
        'examples/unconditional_image_generation/train_unconditional.py',
        'examples/unconditional_image_generation/README.md',
        'examples/unconditional_image_generation/requirements.txt',
        'docs/source/en/training/unconditional_training.md']
    for src in sourcepaths:
        assert src in blobs,src
        data,row=get(f'https://raw.githubusercontent.com/huggingface/diffusers/{sha}/{src}','diffusers/'+src)
        blob=hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()
        assert blob==blobs[src]['sha'];row['git_blob_sha1']=blob
    model=getjson('https://huggingface.co/api/models/google/ddpm-cifar10-32?blobs=true','model-api.json')
    msha=model['sha'];assert msha=='267b167dc01f0e4e61923ea244e8b988f84deb80'
    mf={r['rfilename']:r for r in model['siblings']}
    for name in ['README.md','config.json','model_index.json','scheduler_config.json','modeling_ddpm.py']:
        data,row=get(f'https://huggingface.co/google/ddpm-cifar10-32/resolve/{msha}/{name}','model/'+name)
        blob=hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()
        assert blob==mf[name]['blobId'];row['git_blob_sha1']=blob
    get('https://cave.cs.toronto.edu/kriz/cifar.html','cifar.html')
    pypi=getjson('https://pypi.org/pypi/diffusers/0.35.2/json','diffusers-pypi.json')
    wheel=next(f for f in pypi['urls'] if f['filename']=='diffusers-0.35.2-py3-none-any.whl')
    data,row=get(wheel['url'],wheel['filename'])
    assert row['sha256']==wheel['digests']['sha256']=='d50d5e74fdd6dcf55e5c1d304bc52cc7c2659abd1752740d736d7b54078b4db5'
    assert len(data)==wheel['size']==4121649
    target=CACHE/'wheel-package';target.mkdir()
    extracted=[]
    with zipfile.ZipFile(CACHE/wheel['filename']) as z:
        assert sum(i.file_size for i in z.infolist())<100000000
        for info in z.infolist():
            rel=PurePosixPath(info.filename)
            assert not rel.is_absolute() and '..' not in rel.parts
            dest=target.joinpath(*rel.parts).resolve();assert dest.is_relative_to(target.resolve())
            if info.is_dir():continue
            dest.parent.mkdir(parents=True,exist_ok=True);data=z.read(info);dest.write_bytes(data)
            extracted.append({'path':dest.relative_to(ROOT).as_posix(),'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest()})
    checked=[]
    for src in sourcepaths:
        if src.startswith('src/'):
            assert (target/src[4:]).read_bytes()==(CACHE/'diffusers'/src).read_bytes(),src
            checked.append(src)
    manifest.update(completed=True,finished_at=datetime.now(timezone.utc).isoformat(),
        diffusers={'version':'0.35.2','commit':sha,'commit_date':commit['commit']['committer']['date'],
                   'selected_source_files':len(sourcepaths),'wheel_matches_selected_sources':checked},
        model={'id':'google/ddpm-cifar10-32','revision':msha,'card_license':model.get('cardData',{}).get('license'),
               'license_file_present':any(r['rfilename'].upper().split('/')[-1] in ['LICENSE','LICENSE.MD','LICENSE.TXT'] for r in model['siblings']),
               'weight_metadata_only':mf['diffusion_pytorch_model.safetensors'],'local_weight_verified':False},
        extracted_wheel_files=extracted)
except Exception as e:
    manifest['error']=repr(e);raise
finally:
    with path.open('x',encoding='utf-8') as f:json.dump(manifest,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps({'source_assets':len(rows),'source_bytes':sum(r['bytes'] for r in rows),
                  'wheel_files':len(extracted),'wheel_matches':len(checked),'model_weights_downloaded':False}))
