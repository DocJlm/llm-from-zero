from pathlib import Path
import hashlib,json,urllib.request
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;C=R/'.references/doorway-world-assets-v1'
assert (C/'washington-ply.html').exists() and not (C/'plyfile-usage.html').exists()
opener=urllib.request.build_opener(urllib.request.ProxyHandler({'https':'http://127.0.0.1:7897'}))
def rec(p,url):return {'path':p.relative_to(R).as_posix(),'url':url,'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
def fetch(name,url):
    p=C/name;assert not p.exists()
    with opener.open(url,timeout=60) as response:raw=response.read(2*1024*1024+1);status=response.status
    assert status==200 and len(raw)<=2*1024*1024;p.write_bytes(raw);return rec(p,url)
rows=[rec(C/'washington-ply.html','https://grail.cs.washington.edu/projects/mview/submit.htm')]
rows.append(fetch('plyfile-1.1.5.json','https://pypi.org/pypi/plyfile/1.1.5/json'))
meta=json.loads((C/'plyfile-1.1.5.json').read_text('utf8'));file=next(x for x in meta['urls'] if x['filename']=='plyfile-1.1.5-py3-none-any.whl')
assert file['digests']['sha256']=='675c0fc22b949c49398f5ed6725a1d781f6a9f7625b42232c02198f6509c4ae3'
wheel=fetch(file['filename'],file['url']);assert wheel['sha256']==file['digests']['sha256'];rows.append(wheel)
record={'files':rows,'temporary_checker':'plyfile1.1.5 GPLv3+','installed_to_environment':False,'included_in_book_or_asset_package':False,
        'source_code_full_read':False,'web_selected_reading':[
          {'url':'https://grail.cs.washington.edu/projects/mview/submit.htm','range':'mesh section lines0-35','observation':'ASCII vertex/face list, zero-based indices, right-hand-rule CCW normals, optional byte colors'},
          {'url':'https://python-plyfile.readthedocs.io/en/latest/usage.html','range':'read/header/property examples0-88 and creating intro160-162','observation':'PlyData.read structured arrays and list properties; external checker scope is parsing, not quality'},
          {'url':'https://pypi.org/project/plyfile/','range':'identity/license/current release1.1.5 and SHA256','observation':'GPLv3+ external checker remains in ignored cache, not copied into asset runtime'}],
        'failures':[{'url':'https://paulbourke.net/dataformats/ply/','result':'explicit bot block; not retried'},
                    {'url':'https://www.graphics.stanford.edu/software/vrip/guide/','result':'web timeout'},
                    {'url':'https://www.mathworks.com/help/vision/ug/the-ply-format.html','result':'web404'},
                    {'url':'https://python-plyfile.readthedocs.io/en/latest/usage.html','result':'web text available; direct snapshot403, not retried'}],
        'new_full_reading_credit':0,'new_Datawhale_credit':0}
(D/'acquisition.json').write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print(json.dumps({'cached_files':3,'wheel_sha256':wheel['sha256'],'dependency_installs':0}))
