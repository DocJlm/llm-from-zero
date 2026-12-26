"""Rebuild four reader manifests from their masked inputs. Never edits an author report."""
from hashlib import sha256
from importlib import import_module
from pathlib import Path
from zipfile import ZipFile
import json

from part17_reader_zip import ROOT,HERE,digest,read

b=import_module('edition-rebuild-20261226')
BASE='dc480e1c40ecfdcb5440d357bf1386e2c8bc04db'
LEDGER=HERE/'lab-linked-outputs-20261215.json'
assert digest(LEDGER)=='d9a99c54739a5272a52ec10b4d538d258fa57dadf0ee66f936056bc54ef9b89c'
BOOK=read(LEDGER)['pairs']
ARCHIVES={
    98:('vision-alignment/vision-alignment','1c20cec1264776f8ce3579aea95924634ea952dfd0f18b4869dbd81dc2cf5fb4',747),
    107:('video-time-evidence/video-time-evidence','c522bfbbccd96c7512f78788c2fc2bcf9e2d24755b3e2a22f0e2fc67111d5302',340),
    123:('123-assistant-research/assistant-research-v1','b0afb73c2326204c9d8a9be7ef4bc825e9188c2666bb9b308879215065a31949',2091)
}
GROUPS={98:([19],'artifacts',[232]),107:([0,1,2,3],'saved_artifacts_excluding_report_and_parent_command',[44]),
        123:([8,9],'files',[46,8])}
PAIRS=[BOOK[i] for ids,_,_ in GROUPS.values() for i in ids]
REPORTS={p['report'] for p in PAIRS}
LEAVES={p['original_file'] for p in PAIRS}
NAMES=REPORTS|LEAVES


def sha(raw):
    return sha256(raw).hexdigest()


def archive(n):
    return 'docs/public/labs/'+ARCHIVES[n][0]+'.zip'


def checked(path,n,tree=None):
    """Check embedded lists, including all case aliases. Compare repository paths if supplied."""
    stem,pin,count=ARCHIVES[n]
    assert digest(path)==pin
    prefix='' if n==123 else stem.split('/')[0]+'/'
    ids,group,sizes=GROUPS[n]
    reports=list(dict.fromkeys(BOOK[i]['report'] for i in ids))
    selected={BOOK[i][field] for i in ids for field in ['report','original_file']}
    attachments={'LICENSE.md','START.txt','THIRD_PARTY_NOTICES.md'}
    if n==123:attachments.update(['MANIFEST.json','PACKAGE-SCOPE.txt','SOURCES.txt'])
    entries=cases=0
    changed=[]
    with ZipFile(path) as z:
        paths={k.removeprefix(prefix):k for k in z.namelist()}
        assert len(paths)==len(z.namelist())==count and all(prefix+k==v for k,v in paths.items())
        assert {k for k in paths if '/' not in k}==attachments
        assert all(k in attachments or k.startswith(('docs/','labs/','research/')) for k in paths)
        def check(item,base):
            key=base+item['path']
            raw=z.read(paths[key])
            assert len(raw)==item['bytes'] and sha(raw)==item['sha256'],key
            return key
        for name,size in zip(reports,sizes,strict=True):
            obj=json.loads(z.read(paths[name]))
            folder='' if n==107 else name.rsplit('/',1)[0]+'/'
            listed={check(item,folder):item for item in obj[group]}
            assert len(obj[group])==len(listed)==size
            entries+=size
            if n==107:
                for row in obj['cases']:
                    entry=row['artifact']
                    assert listed[check(entry,'')]==entry
                    cases+=1
                assert cases==34
        if tree is not None:
            for key,member in paths.items():
                if key in attachments:continue
                assert key in tree and tree[key][0]=='100644',key
                if b.trial.identify('blob',z.read(member))!=tree[key][1]:
                    changed.append(key)
        data={key:z.read(paths[key]) for key in selected}
    return data,dict(lab=n,zip=pin,members=count,packageOnly=sorted(attachments),
                     compared=count-len(attachments) if tree is not None else 0,
                     entries=entries,cases=cases,changed=sorted(changed))


def inputs():
    original={k:b.git(ROOT,'show',BASE+':'+k) for k in NAMES}
    masks=b.tools.masks(Path(b.history.source.profile()))
    expected={key:b.tools.replace_home(raw,masks)[0] for key,raw in original.items()}
    assert {k for k in expected if expected[k]!=original[k]}==LEAVES|{BOOK[19]['report']}
    return original,expected


def repair(original,expected,tree,package):
    assert len(NAMES)==11 and set(original)==set(expected)==set(tree)==set(package)==NAMES
    assert expected==tree and all(tree[k]==package[k] for k in LEAVES)
    changes=[]
    patches={}
    for name in sorted(REPORTS):
        raw=tree[name]
        obj=json.loads(raw)
        for entry in PAIRS:
            if entry['report']!=name:continue
            key=entry['original_file']
            before,after=sha(original[key]),sha(tree[key])
            assert before!=after
            for field in entry['fields']:
                item=obj
                for part in field.split('/')[:-1]:
                    item=item[int(part)] if isinstance(item,list) else item[part]
                ref=key if name.startswith('labs/107-') else key.removeprefix(name.rsplit('/',1)[0]+'/')
                assert item['path']==ref and item['bytes']==len(original[key])==len(tree[key])
                assert field.endswith('/sha256') and item['sha256']==before
                item['sha256']=after
                changes.append(dict(report=name,field=field,path=key,old=before,new=after))
            assert raw.count(before.encode())==len(entry['fields'])
            raw=raw.replace(before.encode(),after.encode())
        assert json.loads(raw)==obj and raw==package[name] and len(raw)==len(tree[name])
        patches[name]=raw
    assert len(changes)==10 and {**tree,**patches}==package
    return patches,changes


def verify(original,expected,tree,package):
    patches,changes=repair(original,expected,tree,package)
    refused=[]
    for key in sorted(tree):
        bad=tree[key][:-1]+bytes([tree[key][-1]^1])
        try:repair(original,expected,{**tree,key:bad},package)
        except AssertionError:refused.append(key)
        else:raise AssertionError(key)
    return patches,dict(fields=changes,refused=refused)


if __name__=='__main__':
    if not __debug__:raise RuntimeError('Enable assertions')
    old,masked=inputs()
    contents={}
    for n in GROUPS:
        files,info=checked(ROOT/archive(n),n)
        contents.update(files)
        print(n,info['entries'],info['cases'])
    patch,summary=verify(old,masked,dict(masked),contents)
    print(len(patch),'reports',len(summary['fields']),'fields',len(summary['refused']),'mutations refused')
