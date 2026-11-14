"""Create corrected reader releases for linked packages with missing relative references."""
from hashlib import sha256
import json
from pathlib import Path
import re
from zipfile import ZipFile, ZIP_DEFLATED, ZipInfo

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
PUBLIC=ROOT/'docs/public/labs'
RELEASES={
    '148-rule-drafts': ['rule-drafts-v1'],
    '153-beat-preservation': ['beat-preservation-workflow-v1'],
    '157-warehouse-route': ['warehouse-score-v1','warehouse-neural-v1','warehouse-prefix-queue-v1'],
    '158-two-counter': ['two-counter-score-v2','two-counter-neural-v1','two-counter-queue-v1'],
    '159-belief-query': ['belief-query-reference-v1'],
    'seed-delivery': ['seed-delivery-companion-v1'],
}


def digest(b):
    return sha256(b).hexdigest()


def encoded(obj):
    return (json.dumps(obj,ensure_ascii=False,indent=2)+'\n').encode()


def release(slug,stem):
    folder=PUBLIC/slug
    old=folder/(stem+'.zip')
    new=folder/(re.sub(r'\d+$',lambda m:str(int(m[0])+1),stem)+'.zip')
    with ZipFile(old) as z:
        assert z.testzip() is None
        blobs={n:z.read(n) for n in z.namelist()}
    if slug=='148-rule-drafts':
        for lab in ('49-moe-mtp','78-speculative-probability'):
            target='related/'+lab+'/README.md'
            link=('../'+lab+'/README.md').encode()
            assert link in blobs['training-design.md']
            blobs['training-design.md']=blobs['training-design.md'].replace(link,target.encode())
            blobs[target]=(ROOT/'labs'/lab/'README.md').read_bytes()
    else:
        target=('153-beat-preservation/' if slug=='153-beat-preservation' else '')+'THIRD_PARTY_NOTICES.md'
        assert target not in blobs
        blobs[target]=(ROOT/'THIRD_PARTY_NOTICES.md').read_bytes()

    manifest=next((n for n in ['PACKAGE-MANIFEST.json','SOURCE-MANIFEST.json','manifest.json','PACKAGE_MANIFEST.json','SHA256SUMS.json'] if n in blobs),None)
    if manifest:
        info=json.loads(blobs.pop(manifest))
        if isinstance(info,list):
            rows=info
        else:
            rows=next(info[k] for k in ('members','source_files','files') if k in info)
        key='name' if 'name' in rows[0] else 'path'
        with_sizes='bytes' in rows[0]
        # Some original manifests only cover a selected set of source files. Preserve that scope.
        listed={r[key] for r in rows}
        with ZipFile(old) as z:
            added=set(blobs)-set(z.namelist())
        for r in rows:
            raw=blobs[r[key]]
            r['sha256']=digest(raw)
            if with_sizes:r['bytes']=len(raw)
        for name in sorted(added-listed):
            row={key:name,'sha256':digest(blobs[name])}
            if with_sizes:row['bytes']=len(blobs[name])
            rows.append(row)
        blobs[manifest]=encoded(info)
    with ZipFile(new,'w') as z:
        for name,b in sorted(blobs.items()):
            member=ZipInfo(name,(2026,11,14,0,0,0))
            member.create_system=3
            member.external_attr=0o100644<<16
            z.writestr(member,b,compress_type=ZIP_DEFLATED)
    with ZipFile(new) as z:
        assert z.testzip() is None and all(z.read(k)==v for k,v in blobs.items())
    if slug=='148-rule-drafts':
        (folder/'PACKAGE-MANIFEST-v2.json').write_bytes(blobs[manifest])
        (folder/'training-design-v2.md.txt').write_bytes(blobs['training-design.md'])
    if slug in ('148-rule-drafts','153-beat-preservation'):
        sums=(folder/'SHA256SUMS.txt').read_text('utf8').splitlines()
        extra=[new]+([folder/'PACKAGE-MANIFEST-v2.json',folder/'training-design-v2.md.txt'] if slug=='148-rule-drafts' else [])
        sums.extend(f'{digest(f.read_bytes())}  {f.name}' for f in extra)
        (folder/'SHA256SUMS-v2.txt').write_bytes(('\n'.join(sums)+'\n').encode())
    return dict(folder=slug,old=old.name,new=new.name,sha256=digest(new.read_bytes()),members=len(blobs),bytes=new.stat().st_size)


if __name__=='__main__':
    records=[release(slug,stem) for slug,stems in RELEASES.items() for stem in stems]
    folder=PUBLIC/'157-warehouse-route'
    d=json.loads((folder/'download-manifest-v2.json').read_bytes())
    replacements={r['old']:r for r in records if r['folder']==folder.name}
    for asset in d['assets']:
        old=Path(asset['path']).name
        if old in replacements:
            r=replacements[old]
            asset.update(path=asset['path'].replace(old,r['new']),url=asset['url'].replace(old,r['new']),
                         bytes=r['bytes'],sha256=r['sha256'])
    (folder/'download-manifest-v3.json').write_bytes(encoded(d))
    (HERE/'companion-releases.json').write_bytes(encoded(records))
    print([(r['new'],r['members']) for r in records])
