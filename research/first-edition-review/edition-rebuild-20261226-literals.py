"""Look only for the known private literals in local delivery files. Do not report their values."""
from collections import Counter
from hashlib import sha256
import json
import re
from importlib import import_module
from io import BytesIO
from pathlib import Path
import sys
from zipfile import ZipFile
from part17_reader_zip import ROOT,read,write,digest

SELF=Path(__file__).resolve()
b=import_module('edition-rebuild-20261226')


def spellings(path,escaped=False):
    prefix=path.as_posix()
    variants={prefix,prefix.replace('/','\\'),prefix.replace('/','\\\\')}
    if escaped:
        return {json.dumps(v,ensure_ascii=True)[1:-1].encode().lower() for v in variants}
    return {v.encode(enc).lower() for v in variants for enc in ('utf8','utf-16le','utf-16be')}


def inventory():
    # Inventory, not a passing publication decision. A closed receipt must retain the findings.
    fields=Counter()
    roots=Counter()
    rawTypes=Counter()
    objects=Counter()
    rows=[]
    locations=Counter()
    def json_paths(obj,key='(root)'):
        if isinstance(obj,list):
            for v in obj:
                json_paths(v,key)
        elif isinstance(obj,dict):
            for k,v in obj.items():
                json_paths(k,'(key)')
                json_paths(v,k)
        elif isinstance(obj,str):
            fragment=obj.lower().replace('\\','/')
            base=ROOT.as_posix().lower()
            if base in fragment:
                fields[key if re.fullmatch('[a-zA-Z0-9_-]{1,62}',key) else '(dynamic)']+=1
                for suffix in fragment.split(base)[1:]:
                    first=suffix.lstrip('/').split('/',1)[0]
                    roots[first if first in ('labs','docs','research','scripts','output','.references','.venv','tmp') else '(other or cwd)']+=1
    def record(path,depth,tag,container,raw):
        locations[path.split('!')[0]]+=1
        if container:
            return
        h=sha256(raw).hexdigest()
        objects[h]+=1
        suffix=Path(path).suffix.lower()
        rawTypes[suffix]+=1
        if suffix=='.json':
            json_paths(json.loads(raw))
        rows.append([path,depth,tag,len(raw),h])
    def finish():
        key=lambda r:tuple(r[:3])
        summary=sha256(json.dumps(sorted(rows,key=key),ensure_ascii=False,separators=(',',':')).encode()).hexdigest()
        return dict(leafRecords=len(rows),uniqueContent=len(objects),containerRecords=sum(locations.values())-len(rows),
                    types=rawTypes,locations=dict(sorted(locations.items())),fields=fields,firstDirectory=roots,
                    recordsDigest=summary,unresolved=bool(rows),noModelLoaded=True)
    return record,finish


def inspect(work):
    site,=work.glob('pages-*')
    assert (work/'bundle.log').is_file()
    manifest=read(site/'manifest.json')
    assert not manifest['uploaded'] and manifest['tag']==b.prev.PREVIEW
    home=b.history.source.profile()
    person=b.history.variants(b.history.scan.local_paths(home))
    addresses=b.prev.source.needles(b.prev.source.contact())
    # Physical roots may not resemble the profile name.
    direct=spellings(ROOT)
    escaped=spellings(ROOT,True)
    staged=spellings(work)
    positive=[(home.encode('utf8'),True,False,False),
              (home.encode('utf-16le'),True,False,False),
              (b.prev.source.contact(),False,True,False),
              (str(ROOT).encode('utf8'),False,False,True)]
    def findings(data):
        lowered=data.lower()
        return (bool(b.history.matches(data,person)), b.prev.source.matched(data,addresses),
                any(item in lowered for item in direct|staged))
    # The temporary directory sits inside the home path, so the checks can overlap.
    for raw,profile,email,root in positive:
        found=findings(raw)
        assert all(not expected or value for expected,value in zip((profile,email,root),found,strict=True))
    buckets=Counter()
    findingsByType=Counter()
    record,finish=inventory()
    counts=Counter()
    def visit(raw,name,depth):
        assert depth<10
        buckets['outer' if depth==0 else 'members']+=1
        buckets['outerBytes' if depth==0 else 'memberBytes']+=len(raw)
        flags=findings(raw)
        if any(flags):
            keys=[k for k,v in zip(['profile','contact','projectOrStage'],flags,strict=True) if v]
            findingsByType.update(keys)
        if flags[2] or b'\\u' in raw:
            low=raw.lower()
            if any(p in low for p in staged):
                counts['stage']+=1
            if any(p in low for p in direct):
                counts['literal']+=1
                tag='literal'
            elif any(p in low for p in escaped):
                counts['escapedOnly']+=1
                tag='escaped'
            else:
                tag=None
            if tag:
                container=raw.startswith((b'PK\x03\x04',b'PK\x05\x06'))
                record(name,depth,tag,container,raw)
        if name.lower().endswith('.zip') or raw.startswith((b'PK\x03\x04',b'PK\x05\x06')):
            buckets['nested' if depth else 'zip']+=1
            with ZipFile(BytesIO(raw)) as z:
                for entry in z.infolist():
                    if entry.is_dir():
                        continue
                    assert entry.file_size<256*1024**2
                    visit(z.read(entry),name+'!'+entry.filename,depth+1)
    for group in ('pages','release'):
        for p in (site/group).rglob('*'):
            if p.is_file():
                visit(p.read_bytes(),p.relative_to(site).as_posix(),0)
    assert buckets['zip']==200
    print(dict(buckets),dict(findingsByType),flush=True)
    if any(k in findingsByType for k in ('profile','contact')) or counts['stage']:
        raise ValueError('Known private contact, profile or temporary directory found')
    result=dict(program=digest(SELF),manifest=digest(site/'manifest.json'),counts=buckets,controls=len(positive),
                matches=dict(findingsByType),projectMatches=counts,review=finish(),uploaded=False)
    assert counts['literal']==findingsByType['projectOrStage']
    assert result['review']['containerRecords']+result['review']['leafRecords']==sum(counts.values())
    write(work/'literals.json',result)
    print(counts,result['review']['types'],result['review']['uniqueContent'],flush=True)


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions')
    inspect(Path(sys.argv[1]).resolve(strict=True))
