"""Read pinned non-weight files. Discard the download area and the isolated wheel after verification."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha1,sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.request import urlopen
import json
import subprocess
import sys
import time

SELF=Path(__file__).resolve()
ROOT=SELF.parents[2]
INSTRUCT='HuggingFaceTB/SmolLM3-3B'
VERSIONS={'early':(INSTRUCT,'a07cc9a04f16550a088caea529712d1d335b0ac1'),
          'later':(INSTRUCT,'fcdab600285a1a9288ed2b08a38e2499bb9cca79'),
          'base':(INSTRUCT+'-Base','d78a42f79198603e614095753484a04c10c2b940')}
URL='https://huggingface.co/'
WHEEL='transformers-4.57.6-py3-none-any.whl'
PACKAGE='https://files.pythonhosted.org/packages/03/b8/e484ef633af3887baeeb4b6ad12743363af7cce68ae51e938e00aaa0529d/'
PIN='4c9e9de11333ddfe5114bc872c9f370509198acf0b87a832a0ab9458e2bd0550'


def sha(data):
    return sha256(data).hexdigest()


def get(url,limit):
    for i in range(3):
        try:
            with urlopen(url,timeout=45) as r:
                assert r.status==200 and r.geturl().startswith('https://')
                raw=r.read(limit+1)
            assert len(raw)<=limit
            return raw
        except OSError:
            if i==2:raise
            time.sleep(2**i)


def receive(tmp):
    def listing(item):
        k,(name,pin)=item
        api=json.loads(get(URL+'api/models/'+name+'/revision/'+pin+'?blobs=true',1_000_000))
        assert api['sha']==pin
        entries={x['rfilename']:dict(blob=x['blobId'],bytes=x['size'],lfs=x.get('lfs',{}).get('sha256'))
                 for x in api['siblings']}
        return k,dict(name=name,revision=pin,inventory=entries,license=api['cardData'].get('license'))
    with ThreadPoolExecutor(max_workers=3) as pool:
        docs=dict(pool.map(listing,VERSIONS.items()))
    a,b=[docs[k]['inventory'] for k in ['early','later']]
    assert set(a)==set(b) and [k for k in a if a[k]!=b[k]]==['chat_template.jinja']
    jobs=[]
    for k in docs:
        (tmp/k).mkdir()
        files=['config.json','generation_config.json']
        if k!='base':files+=['chat_template.jinja']
        if k=='later':files+=['tokenizer.json','tokenizer_config.json','special_tokens_map.json']
        jobs.extend((k,p) for p in files)
    def fetch(job):
        k,p=job
        record=docs[k]
        item=record['inventory'][p]
        assert 0<item['bytes']<18_000_000
        link=URL+record['name']+'/resolve/'+record['revision']+'/'+p
        data=get(link,item['bytes'])
        h=sha(data)
        assert len(data)==item['bytes']
        if item['lfs']:assert item['lfs']==h
        else:assert sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()==item['blob']
        file=tmp/k/p
        file.write_bytes(data)
        assert file.read_bytes()==data
        return k+'/'+p,h
    with ThreadPoolExecutor(max_workers=3) as pool:
        checks=dict(pool.map(fetch,jobs))
    wheel=tmp/WHEEL
    raw=get(PACKAGE+WHEEL,11993498)
    assert sha(raw)==PIN
    wheel.write_bytes(raw)
    subprocess.run([sys.executable,'-B','-m','pip','--disable-pip-version-check','install','--no-deps',
        '--no-index','--no-cache-dir','--no-compile','--target',str(tmp/'libs'),str(wheel)],check=True)
    record=dict(loader=sha(SELF.read_bytes()),sources=docs,received=checks,wheel=PIN,weightsDownloaded=False)
    (tmp/'sources.json').write_text(json.dumps(record,indent=2,ensure_ascii=False)+'\n','utf8')
    print('verified',len(jobs),sum((tmp/k).stat().st_size for k in checks),flush=True)


if __name__=='__main__':
    if not __debug__:raise RuntimeError('Enable assertions')
    with TemporaryDirectory(dir=ROOT/'.references',prefix='switches-') as work:
        tmp=Path(work)
        print(tmp.name,flush=True)
        receive(tmp)
        for _ in range(1000):
            if (tmp/'reviewed').is_file():break
            time.sleep(3)
        else:raise TimeoutError('No review')
    assert not tmp.exists()
    print('released',flush=True)
