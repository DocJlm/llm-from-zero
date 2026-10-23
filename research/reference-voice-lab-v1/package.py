from pathlib import Path
import hashlib,json,zipfile
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/143-reference-voice'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
files=sorted(p for p in L.rglob('*') if p.is_file());assert not any(p.suffix in ['.pt','.pth','.pyc'] or '__pycache__' in p.parts for p in files)
manifest={'schema':1,'scope':'Original Lab143 portable source/data/small evidence;no model checkpoint,upstream snapshot,environment orcredentials','files':[{'path':p.relative_to(L).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p)} for p in files]};(L/'MANIFEST.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf8');files.append(L/'MANIFEST.json');files.sort();out=D/'lab143-reference-voice-v1.zip';assert not out.exists()
with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED,compresslevel=9) as z:
 for p in files:
  info=zipfile.ZipInfo('143-reference-voice/'+p.relative_to(L).as_posix(),(2026,10,23,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED;z.writestr(info,p.read_bytes())
with zipfile.ZipFile(out) as z:
 assert z.testzip() is None and len(z.namelist())==len(files)
 for p in files:assert z.read('143-reference-voice/'+p.relative_to(L).as_posix())==p.read_bytes()
index=[{'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p)} for p in files];(D/'lab-file-index.json').write_text(json.dumps(index,ensure_ascii=False,indent=2)+'\n',encoding='utf8');report={'passed':True,'path':out.relative_to(R).as_posix(),'members':len(files),'bytes':out.stat().st_size,'sha256':sha(out)};(D/'package.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8');print(report)
