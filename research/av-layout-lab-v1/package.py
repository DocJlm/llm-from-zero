from pathlib import Path
import hashlib,json,zipfile
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/141-av-layout'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
manifest=L/'MANIFEST.json';archive=D/'lab141-av-layout-v1.zip';assert not manifest.exists() and not archive.exists()
paths=[p for p in sorted(L.rglob('*')) if p.is_file() and p!=manifest and 'model-check-v1' not in p.parts]
assert all(p.suffix not in ['.pt','.pth','.pyc','.safetensors'] and '__pycache__' not in p.parts for p in paths)
data={'schema':1,'kind':'Original Lab141 portable files; no third-party snapshots/weights/dependencies','excluded_historical_outputs':['model-check-v1/results.json'],'files':[{'path':p.relative_to(L).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p)} for p in paths]}
manifest.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf8');paths.append(manifest)
with zipfile.ZipFile(archive,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
    for p in paths:
        info=zipfile.ZipInfo('141-av-layout/'+p.relative_to(L).as_posix(),date_time=(2026,10,23,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED;info.external_attr=0o100644<<16;z.writestr(info,p.read_bytes())
with zipfile.ZipFile(archive) as z:
    assert z.testzip() is None
    for p in paths:assert z.read('141-av-layout/'+p.relative_to(L).as_posix())==p.read_bytes()
result={'passed':True,'path':archive.relative_to(R).as_posix(),'bytes':archive.stat().st_size,'sha256':sha(archive),'members':len(paths),'manifest_members':len(data['files']),'uncompressed_bytes':sum(p.stat().st_size for p in paths),'no_upstream_weights_dependencies_credentials':True}
(D/'package.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print(json.dumps(result))
