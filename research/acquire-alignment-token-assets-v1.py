"""Acquire three tokenizer assets and dependency release metadata; never weights."""
from pathlib import Path
import hashlib
import importlib.util
import json

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/'.references/multimodal-alignment/token-assets-v1'
MANIFEST = ROOT/'research/manifests/multimodal-alignment-token-assets-v1.json'


def main():
    if MANIFEST.exists():
        raise RuntimeError('preserve existing acquisition')
    spec = importlib.util.spec_from_file_location('acquire',ROOT/'research/acquire-clip-primary-v1.py')
    helper = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(helper)
    checkpoints = json.loads((ROOT/'research/manifests/multimodal-alignment-checkpoints-v1.json').read_text(encoding='utf-8'))
    assets=[]
    for model in checkpoints['models']:
        names = ['merges.txt','vocab.json'] if model['key']=='clip' else ['spiece.model']
        remote = {r['rfilename']:r for r in model['remote_tokenizer_metadata']}
        for name in names:
            declaration=remote[name]
            assert declaration['size']<1_000_000
            raw, request=helper.fetch(f"https://huggingface.co/{model['repository']}/resolve/{model['revision']}/{name}",OUT/model['key']/name)
            assert len(raw)==declaration['size']
            if declaration.get('lfs'):
                algorithm='sha256'
                actual=hashlib.sha256(raw).hexdigest()
                expected=declaration['lfs']['sha256']
            else:
                algorithm='git-blob-sha1'
                actual=hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
                expected=declaration['blobId']
            assert actual==expected,(name,actual,expected)
            assets.append(dict(model=model['key'],name=name,request=request,remote_identity_verified=dict(algorithm=algorithm,value=actual),reading='bytes verified only; vocabulary not interpreted',executed=False))
    dependencies=[]
    for name,version in [('ftfy','6.3.1'),('sentencepiece','0.2.1'),('protobuf','6.33.2')]:
        raw,request=helper.fetch(f'https://pypi.org/pypi/{name}/{version}/json',OUT/'dependencies'/(name+'.json'))
        info=json.loads(raw)
        assert info['info']['version']==version and not info['info']['yanked']
        candidates=[dict(filename=f['filename'],sha256=f['digests']['sha256'],size=f['size'],requires_python=f.get('requires_python'))
                    for f in info['urls'] if f['packagetype']=='bdist_wheel' and ('none-any' in f['filename'] or ('win_amd64' in f['filename'] and ('cp313' in f['filename'] or 'abi3' in f['filename'])))]
        dependencies.append(dict(name=name,version=version,metadata=request,requires_python=info['info'].get('requires_python'),
                                 requires_dist=info['info'].get('requires_dist'),compatible_candidate_wheels=candidates,
                                 installed=False,wheel_downloaded=False,scope='release fields only; not library implementation review'))
    helper.save(MANIFEST,(json.dumps(dict(assets=assets,dependencies=dependencies,weights_downloaded=False),ensure_ascii=False,indent=2)+'\n').encode())
    print(json.dumps(dict(manifest=helper.identity(MANIFEST),assets=[a['request']['identity'] for a in assets],dependencies=dependencies),ensure_ascii=False))


if __name__=='__main__':
    main()
