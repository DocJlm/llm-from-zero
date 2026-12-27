"""Check the exact model-card files and four 32px examples. No model execution or weight downloads."""
from datetime import datetime,timezone
from hashlib import sha1,sha256
from io import BytesIO
import json
from pathlib import Path
import re
import time
import requests
from PIL import Image
from part17_reader_zip import ROOT,HERE,digest,read

SELF=Path(__file__).resolve()
PIN='267b167dc01f0e4e61923ea244e8b988f84deb80'
REPO='google/ddpm-cifar10-32'
URL='https://huggingface.co/'+REPO
META=ROOT/'research/manifests/multimodal-image-diffusion-c-open-v1.json'
C=HERE/'part16-c-native'
APPROVED=HERE/'part16-c-inputs.json'
NATIVE=C/'C01-assets/report.json'
MEDIA=ROOT/'docs/public/labs/cifar-chains'


def sha(data):
    return sha256(data).hexdigest()


def picture(data):
    with Image.open(BytesIO(data)) as im:
        assert im.format=='PNG' and im.size==(32,32)
        rgb=im.convert('RGB')
        return sha(rgb.tobytes())


def bounded(client,url,size):
    for attempt in range(3):
        with client.get(url,timeout=30,stream=True) as r:
            if r.status_code in (429,500,502,503,504):
                time.sleep(2**attempt)
                continue
            assert r.status_code==200,(url,r.status_code)
            pieces=[]
            for block in r.iter_content(4096):
                pieces.append(block)
                assert sum(map(len,pieces))<=size
            return b''.join(pieces)
    raise RuntimeError('missing response')


def acquire():
    files={Path(f['path']).name:f for f in read(META)['files'] if '/model/' in f['path']}
    assert len(files)==5
    refs={'manifest':digest(META),'experiment':digest(APPROVED),'execution':digest(NATIVE)}
    c=read(NATIVE)
    got={}
    imgs={}
    big={}
    with requests.Session() as client:
        address='https://huggingface.co/api/models/'+REPO+'/revision/'+PIN+'?blobs=true'
        meta=json.loads(bounded(client,address,150000))
        assert meta['id']==REPO and meta['sha']==PIN and meta['cardData']['license']=='apache-2.0'
        frozen={r['rfilename']:r for r in meta['siblings']}
        assert len(frozen)==len(meta['siblings'])==12
        controls=[f'images/generated_image_{i}.png' for i in range(4)]
        for name in [*sorted(files),*controls]:
            item=frozen[name]
            assert item['size']<3500 and 'lfs' not in item
            raw=bounded(client,URL+'/resolve/'+PIN+'/'+name,item['size'])
            assert len(raw)==item['size']
            blob=sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
            assert blob==item['blobId']
            identity=dict(bytes=len(raw),git=blob,sha256=sha(raw))
            if name in files:
                source=ROOT/files[name]['path']
                assert source.read_bytes()==raw and sha(raw)==files[name]['sha256']
                if name in c['model_configs']:assert c['model_configs'][name]==sha(raw)
                if name=='README.md':
                    content=raw.decode('utf8')
                    assert 'license: apache-2.0' in content
                    links=re.findall(r'\!\[sample_\d+\]\(([^)]+)\)',content)
                    assert links==[URL+'/resolve/main/'+n for n in controls]
                    identity['lines']=len(content.splitlines())
                got[name]=identity
            else:
                identity['rgb']=picture(raw)
                imgs[name]=identity
            print(name,len(raw),flush=True)
        for ext in ('bin','safetensors'):
            name='diffusion_pytorch_model.'+ext
            e=frozen[name]
            assert e['size']==e['lfs']['size'] and e['size']>140000000
            big[name]=dict(bytes=e['size'],sha256=e['lfs']['sha256'],git=e['blobId'])
    assert set(frozen)==set(got)|set(big)|set(imgs)|{'.gitattributes'}
    assert big['diffusion_pytorch_model.safetensors']['sha256']==c['weight_sha256']
    assert c['model_configs'].keys()<=got.keys()
    assert len({v['rgb'] for v in imgs.values()})==4
    return dict(program=digest(SELF),repo=REPO,revision=PIN,at=datetime.now(timezone.utc).isoformat(timespec='seconds'),
                metadata=address,refs=refs,cardLicense=meta['cardData']['license'],texts=got,samples=imgs,
                weightsMetadataOnly=big,downloadedWeights=False,executedUpstream=False,persistedCopies=False)


if __name__=='__main__':
    if not __debug__:raise RuntimeError('Use assertions')
    result=acquire()
    out=SELF.with_suffix('.json')
    if out.exists():
        stored=read(out)
        assert stored==dict(result,at=stored['at'])
    else:
        with out.open('x',encoding='utf8') as f:
            json.dump(result,f,indent=2)
            f.write('\n')
