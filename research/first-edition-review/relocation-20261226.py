"""Join staged delivery paths to current sources, read all members and reconstruct the prior receipt."""
from collections import Counter
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from zipfile import ZipFile
import relocation_inputs as src

SELF=Path(__file__).resolve()
ROOT=src.ROOT
evidence=[]
by_hash=Counter()
by_field=Counter()
by_ext=Counter()
values={}
mirrors={}
raw_counts=Counter()
scripts=Counter()
examples={}


def item(name,raw,order):
    assert order<10
    tag=src.match(raw)
    compressed=src.nested(raw)
    if tag:
        raw_counts[name.split('!')[0]]+=1
        if not compressed:
            ext=Path(name).suffix.lower()
            h=sha256(raw).hexdigest()
            evidence.append([name,order,tag,len(raw),h])
            by_ext[ext]+=1
            by_hash[h]+=1
            package=name.split('!')[0]
            if order==0:
                mirrors[package]=h
            if ext=='.json':
                entries=list(src.fields(json.loads(raw)))
                assert entries
                for field,value in entries:
                    values[package][field]+=1
                    by_field[field]+=1
                    root=src.OLD.as_posix().lower()
                    for segment in value.split(root)[1:]:
                        first=segment.lstrip('/').split('/',1)[0]
                        scripts[first if first in ('labs','docs','research','scripts','output','.references','.venv','tmp') else '(other or cwd)']+=1
                if order==1:
                    examples[package].append([name.split('!')[1],sorted({k for k,v in entries})])
    if compressed or name.lower().endswith('.zip'):
        with ZipFile(BytesIO(raw)) as z:
            for entry in z.infolist():
                if not entry.is_dir():
                    assert entry.file_size<256*1024**2
                    item(name+'!'+entry.filename,z.read(entry),order+1)


def run():
    prev=src.PREVIOUS
    results={}
    for key in sorted(prev['locations']):
        data=src.read_blob(key)
        start=len(evidence)
        values[key]=Counter()
        examples[key]=[]
        item(key,data,0)
        assert raw_counts[key]==prev['locations'][key]
        added=evidence[start:]
        assert added
        prefixes=Counter()
        for path,depth,t,_,h in added:
            member=path.split('!')[-1]
            prefixes['/'.join(member.split('/')[:-1][:3])]+=1
        results[key]=dict(path=src.path_of(key),sha256=sha256(data).hexdigest(),bytes=len(data),
             records=len(added),containers=raw_counts[key]-len(added),types=dict(Counter(Path(e[0]).suffix for e in added)),
             fields=dict(values[key]),byLocation=dict(prefixes))
    assert by_ext==prev['types'] and by_field==prev['fields'] and scripts==prev['firstDirectory']
    assert len(evidence)==prev['leafRecords'] and len(by_hash)==prev['uniqueContent']
    assert raw_counts==prev['locations']
    encoded=json.dumps(sorted(evidence,key=lambda r:tuple(r[:3])),ensure_ascii=False,separators=(',',':')).encode()
    assert sha256(encoded).hexdigest()==prev['recordsDigest']
    for name,h in mirrors.items():
        results[name]['sameMembers']=[n for n,order,t,size,digest in evidence if order>0 and digest==h]
    out=dict(program=src.checksum(SELF),helper=src.checksum(Path(src.__file__)),prior=src.checksum(src.SOURCE),
             recordsDigest=prev['recordsDigest'],files=len(results),leafRecords=len(evidence),uniqueContent=len(by_hash),
             originalNames=len(mirrors),exactCopies=sum(bool(results[k]['sameMembers']) for k in mirrors),filesByKey=results)
    src.save(SELF.with_suffix('.json'),out)
    print(out['files'],len(evidence),len(by_hash),out['exactCopies'],flush=True)
    for k,v in results.items():
        if k.endswith('.zip'):
            print(Path(k).name,v['records'],v['containers'],','.join(sorted(v['fields'])),examples[k][0][0],flush=True)
        else:print(Path(k).name,'duplicate',len(v['sameMembers']),flush=True)


if __name__=='__main__':
    if not __debug__:
        raise ValueError('Enable assertions')
    run()
