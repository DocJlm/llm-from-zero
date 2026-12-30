"""Compare selected upstream identities to the reconstructed reader, site inputs and four downloads."""
from hashlib import sha1,sha256
from importlib import import_module
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile
import json,sys,tarfile
from part17_reader_zip import HERE,ROOT,read,write,digest

runner=import_module('reader-object-view-20261230')
SELF=Path(__file__).resolve()
INPUT=SELF.with_name(SELF.stem+'-inputs.json')
PIN='a5dd4eedb4fa078cce985f92de470db09bfdecb7'
LAB24='labs/24-qwen3/'
LAB109='labs/109-latent-image-generation/'
LAB110='labs/110-diffusion-transformer/'
QWEN=LAB24+'LICENSE-Qwen3-configs.txt'


def sha(data):
    return sha256(data).hexdigest()


def oid(data):
    return sha1(f'blob {len(data)}\0'.encode()+data).hexdigest()


def compare(view=None):
    payload=read(INPUT)
    mounted={}
    def original(name):
        if name not in mounted:
            data=runner.git(ROOT,'show',PIN+':'+name)
            if view:
                assert data==runner.git(view,'show',runner.TIP+':'+name),name
            mounted[name]=data
        return mounted[name]

    def table(name):
        return json.loads(original(name))

    site=table('research/easy-vibe-import.json')
    book=original('LICENSE.md')
    note=original('THIRD_PARTY_NOTICES.md')
    assert b'CC BY-NC-SA 4.0' in book and site['commit'].encode() in note
    assert site['repository'].encode() in note and b'CC BY-NC-SA 4.0' in note
    assert b'THIRD_PARTY_NOTICES.md' in book
    for target,path in [('BOOK-LICENSE.txt','LICENSE.md'),('THIRD_PARTY_NOTICES.txt','THIRD_PARTY_NOTICES.md'),
                        ('Triton-MIT.txt','licenses/Triton-MIT.txt')]:
        assert original('docs/public/notices/'+target)==original(path)
    extra=original('docs/zh-cn/resources/index.md')
    assert site['commit'].encode() in extra and b'/notices/THIRD_PARTY_NOTICES.txt' in extra
    assert b'easy-vibe' in original('labs/96-assistant-delivery/ui/SOURCES.md')
    evidence={(v['repo'],v['path']):v for v in payload['gitHub']}
    used=set()
    def upstream(repo,path,data):
        row=evidence[repo,path]
        assert row['oid']==oid(data),(repo,path)
        used.add((repo,path))
        return row['ref']

    repo='datawhalechina/easy-vibe'
    folder=ROOT/'.references'/repo
    for k in ['README.md','package.json']:
        data=(folder/k).read_bytes()
        assert upstream(repo,k,data)==site['commit']
        if k.endswith('.md'):assert b'creativecommons.org/licenses/by-nc-sa/4.0/' in data
        else:assert json.loads(data)['license']==site['license']=='CC-BY-NC-SA-4.0'
    mapped=[]
    for item in site['files']:
        name=item['source']
        data=(folder/name).read_bytes()
        assert sha(data)==item['original_sha256'] and upstream(repo,name,data)==site['commit']
        dest=item['destination']
        out=original(dest)
        mapped.append(dict(source=name,destination=dest,same=out==data,sha256=sha(out)))
    assert len(mapped)==9 and len(set(r['destination'] for r in mapped))==8
    assert len({r['destination'] for r in mapped if r['same']})==4
    software=[]
    def notice(repo,path,target,revision):
        data=original(target)
        assert upstream(repo,path,data)==revision
        software.append(dict(target=target,sha256=sha(data)))
    triton=original('licenses/Triton-MIT.txt')
    assert digest(ROOT/'.references/training-systems-triton/v3.4.0/LICENSE')==sha(triton)
    assert sha(triton).encode() in note
    notice('triton-lang/triton','LICENSE','licenses/Triton-MIT.txt','c817b9b63d40ead1ed023b7663f5ea14f676f4bc')
    s=original(LAB109+'C_SOURCES_V1.md')
    for repo,up,ref,name in [('CompVis/latent-diffusion','LICENSE','a506df5756472e2ebaf9078affdde2c4f1502cd4','LDM-MIT.txt'),
                             ('CompVis/taming-transformers','License.txt','3ba01b241669f5ade541ce990f7650a3b8f65318','Taming-MIT.txt')]:
        assert ref.encode() in s and name.encode() in s
        notice(repo,up,LAB109+'licenses/'+name,ref)
    tgz=ROOT/'.references/multimodal-latent-image/c-deps-v1/albumentations-0.4.3.tar.gz'
    assert digest(tgz)=='358318cc2f8b5ef5a2cb9834d751172cc4c64fa1ef9c8ed9bb9a0ac7afa25b87'
    assert digest(tgz).encode() in s
    with tarfile.open(tgz,'r:gz') as tar:
        target=LAB109+'licenses/Albumentations-0.4.3-MIT.txt'
        data=tar.extractfile('albumentations-0.4.3/LICENSE').read()
        assert original(target)==data
        software.append(dict(target=target,sha256=sha(data)))
    v=table(LAB110+'c-sources-v1.json')
    for row,(key,repo,path) in zip(v['software_licenses'],[
        ('DiT','facebookresearch/DiT','LICENSE.txt'),('guided_diffusion','openai/guided-diffusion','LICENSE'),
        ('diffusers','huggingface/diffusers','LICENSE')],strict=True):
        target=row['copy']['path']
        assert target.startswith(LAB110+'licenses/')
        assert row['source']['sha256']==row['copy']['sha256']==sha(original(target))
        assert digest(ROOT/row['source']['path'])==row['source']['sha256']
        notice(repo,path,target,v[key]['commit'])
    assert len(used)==len(evidence)==17 and len(software)==7

    configs=table(LAB24+'sources.json')['configs']
    notices=table(LAB24+'license-sources.json')['sources']
    actual={e['model']:e for e in payload['huggingFace']}
    assert len(configs)==len(notices)==len(actual)==8
    assert b'Copyright 2024 Alibaba Cloud' in original(QWEN)
    required=[QWEN,LAB24+'sources.json',LAB24+'license-sources.json']
    for item in configs:
        k=item['model']
        n,=[x for x in notices if x['model']==k]
        assert n['repository']==item['repository'] and n['commit']==item['commit']
        url='https://huggingface.co/'+n['repository']+'/resolve/'+n['commit']+'/'
        assert n['url']==url+'LICENSE' and n['notice_url']==url+'NOTICE'
        assert item['url']==url+'config.json' and n['notice_status']=='404 at fixed revision'
        assert actual[k]['notice']==dict(status=404)
        for label,key,x in [('config',LAB24+item['file'],item),('license',QWEN,n)]:
            buf=original(key)
            assert actual[k][label]==dict(status=200,bytes=len(buf),sha256=sha(buf))
            assert sha(buf)==x['sha256']
        required.append(LAB24+item['file'])
    sums={key:h for h,key in (line.split('  ',1) for line in original('docs/public/labs/archive-checksums.txt').decode().splitlines() if line)}
    selected={}
    for name,files in [('training-systems',[]),('assistant-workbook',[]),
                       ('model-family-experiments',required),('dit-gradients',[v['copy']['path'] for v in v['software_licenses']])]:
        key='labs/'+name+'/'+name+'.zip'
        data=original('docs/public/'+key)
        assert sums[key]==sha(data)
        with ZipFile(BytesIO(data)) as z:
            for f in ['LICENSE.md','THIRD_PARTY_NOTICES.md']+files:
                assert z.read(name+'/'+f)==original(f)
        selected[key]=dict(sha256=sums[key],compared=2+len(files))
    return dict(reader=runner.TIP,author=PIN,program=digest(SELF),inputs=digest(INPUT),
                files={k:sha(data) for k,data in sorted(mounted.items())},web=mapped,licences=software,packages=selected)


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    runner.h.b.repo.last.shell()
    out=SELF.with_suffix('.json')
    if len(sys.argv)>1:
        result=compare(runner.reopen(Path(sys.argv[1])))
        assert not out.exists()
        write(out,result)
    data=read(out)
    assert compare()==data
    print(len(data['files']),'pinned inputs,',len(data['web']),'site mappings,',
          sum(item['compared'] for item in data['packages'].values()),'ZIP members')
