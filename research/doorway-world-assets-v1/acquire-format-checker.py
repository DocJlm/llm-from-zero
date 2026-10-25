from pathlib import Path
import hashlib,json,urllib.request
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;C=R/'.references/doorway-world-assets-v1';C.mkdir(exist_ok=False)
opener=urllib.request.build_opener(urllib.request.ProxyHandler({'https':'http://127.0.0.1:7897'}))
def fetch(name,url,limit=2*1024*1024):
    with opener.open(url,timeout=60) as response:raw=response.read(limit+1);status=response.status
    assert status==200 and len(raw)<=limit
    p=C/name;p.write_bytes(raw)
    return {'path':p.relative_to(R).as_posix(),'url':url,'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}
rows=[]
for name,url in [('washington-ply.html','https://grail.cs.washington.edu/projects/mview/submit.htm'),
                 ('plyfile-usage.html','https://python-plyfile.readthedocs.io/en/latest/usage.html'),
                 ('plyfile-1.1.5.json','https://pypi.org/pypi/plyfile/1.1.5/json')]:rows.append(fetch(name,url))
meta=json.loads((C/'plyfile-1.1.5.json').read_text('utf8'))
file=next(x for x in meta['urls'] if x['filename']=='plyfile-1.1.5-py3-none-any.whl')
assert file['digests']['sha256']=='675c0fc22b949c49398f5ed6725a1d781f6a9f7625b42232c02198f6509c4ae3'
wheel=fetch(file['filename'],file['url']);assert wheel['sha256']==file['digests']['sha256'];rows.append(wheel)
record={'files':rows,'temporary_checker':'plyfile1.1.5 GPLv3+','installed_to_environment':False,'included_in_book_or_asset_package':False,
        'source_code_full_read':False,'documents_read':'Washington mesh section 0-35; plyfile read/header/property examples0-88 and creating intro160-162; PyPI identity/license/release/hash selected sections',
        'denied_source':'paulbourke.net explicitly blocked bots; no retry or bypass. Stanford timeout and MathWorks404 also recorded; used other primary documentation.',
        'new_full_reading_credit':0,'new_Datawhale_credit':0}
(D/'acquisition.json').write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print(json.dumps({'cached_files':len(rows),'wheel_sha256':wheel['sha256'],'dependency_installs':0}))
