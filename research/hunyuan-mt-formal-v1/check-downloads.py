from pathlib import Path
import hashlib,json,shutil,tempfile,zipfile
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;A=R/'docs/public/labs/156-reservation-translation'
package=json.loads((D/'package-check.json').read_text('utf8'));outside=Path(package['outside']).resolve()
assert outside.parent==Path(tempfile.gettempdir()).resolve() and outside.name.startswith('llm-zero-translation156-formal-')
destination=outside/'browser-downloads';destination.mkdir(exist_ok=False);root=(R/'output/playwright/hunyuan-mt-formal').resolve();records=[]
for name,source in [('downloaded-source.zip','translation-source-v1.zip'),('downloaded-ptq.zip','ptq-package-v1.zip'),('downloaded-scorer.zip','scorer-package-v2.zip')]:
 src=(root/name).resolve();dst=(destination/name).resolve();assert src.is_relative_to(root) and dst.is_relative_to(outside) and src.is_file() and not dst.exists()
 raw=src.read_bytes();assert raw==(A/source).read_bytes()
 with zipfile.ZipFile(src) as z:assert z.testzip() is None;count=len(z.namelist())
 digest=hashlib.sha256(raw).hexdigest();shutil.move(str(src),str(dst));assert hashlib.sha256(dst.read_bytes()).hexdigest()==digest
 records.append({'captured_at':src.relative_to(R).as_posix(),'preserved_at':str(dst),'public_name':source,'members':count,'bytes':len(raw),'sha256':digest})
result={'passed':True,'downloads':3,'scope':'Only three verified downloads moved into this batch owned external package directory; no rerun of models','files':records}
(D/'download-check.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n');print(json.dumps({'passed':True,'downloads':3,'members':[r['members'] for r in records]}))
