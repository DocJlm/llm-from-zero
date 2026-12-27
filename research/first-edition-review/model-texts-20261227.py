"""Compare only changed small text inputs. Never import code from the external repositories."""
from concurrent.futures import ThreadPoolExecutor
from difflib import SequenceMatcher
from hashlib import sha1,sha256
from pathlib import Path
from urllib.request import urlopen
import json
import time
from part17_reader_zip import ROOT, HERE, read, digest, write

SELF = Path(__file__).resolve()
LIST = HERE/'model-directories-20261227.json'
CACHE = ROOT/'.references/model-texts-20261227'
SIDES = ('old','later')
PICKS = {'README.md','chat_template.jinja','tokenizer_config.json','processor_config.json',
         'config.json','encoding_k3.py','.gitattributes'}


def download(url, size):
    for attempt in range(3):
        try:
            with urlopen(url,timeout=35) as response:
                assert response.status==200 and response.geturl().startswith('https://')
                return response.read(size+1)
        except OSError:
            if attempt==2:raise
            time.sleep(3*(attempt+1))


def get(item):
    i,row,name,side,entry=item
    data=None
    size=entry['size']
    assert 0<size<250000 and name in PICKS and row['service']=='models'
    url='https://huggingface.co/'+row['repo']+'/resolve/'+row[side]+'/'+name
    path=CACHE/str(i)/side/name
    possibilities=[path]
    if side=='old':
        repo=row['repo'].split('/')[-1]
        possibilities.extend([ROOT/'.references/mistral-general-adopted-v1/hf'/repo/name,
                              ROOT/'.references/molmo-grounding'/repo/name])
    for local in possibilities:
        if local.is_file() and local.stat().st_size==size:
            candidate=local.read_bytes()
            if sha1(b'blob '+str(size).encode()+b'\0'+candidate).hexdigest()==entry['id']:
                data=candidate
                break
    if data is None:
        data=download(url,size)
        time.sleep(.7)
    assert len(data)==size and sha1(b'blob '+str(size).encode()+b'\0'+data).hexdigest()==entry['id'],url
    data.decode('utf8')
    if not path.exists():
        path.parent.mkdir(exist_ok=True,parents=True)
        path.write_bytes(data)
    assert path.read_bytes()==data
    return dict(url=url,size=size,sha256=sha256(data).hexdigest())


def changes(a,b,prefix=''):
    if a==b:return []
    if isinstance(a,dict) and isinstance(b,dict):
        keys=sorted(set(a)|set(b))
        return [x for k in keys for x in ([prefix+'/'+k] if k not in a or k not in b
                                          else changes(a[k],b[k],prefix+'/'+k))]
    return [prefix]


def main():
    jobs=[]
    for i,row in enumerate(read(LIST)['records']):
        if row['service']!='models':continue
        for name,change in row['differences'].items():
            if name not in PICKS or change['status']!='changed':continue
            for side in SIDES:jobs.append((i,row,name,side,change[side]))
    # The nineteenth modified pair is a Pythia weight file, already checked separately.
    assert len(jobs)==36,len(jobs)
    result={}
    with ThreadPoolExecutor(max_workers=3) as pool:
        for (i,row,name,side,_),item in zip(jobs,pool.map(get,jobs),strict=True):
            key=f'{i}/{name}'
            result.setdefault(key,{})[side]=item
            if side=='later':
                left,right=[(CACHE/str(i)/s/name).read_bytes() for s in SIDES]
                assert left!=right
                if name.endswith('.json'):
                    result[key]['fields']=changes(json.loads(left),json.loads(right))
                else:
                    result[key]['edits']=[list(v) for v in SequenceMatcher(
                         None,left.splitlines(),right.splitlines(),autojunk=False).get_opcodes() if v[0]!='equal']
                print(key,result[key].get('fields',len(result[key].get('edits',[]))),flush=True)
    record=dict(driver=digest(SELF),input=digest(LIST),positions=len(jobs),
                bytes=sum(p[s]['size'] for p in result.values() for s in SIDES),pairs=result)
    out=SELF.with_suffix('.json')
    if not out.exists():write(out,record)
    assert read(out)==record


if __name__=='__main__':
    if not __debug__:raise RuntimeError('Enable assertions')
    main()
