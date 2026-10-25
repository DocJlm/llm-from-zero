from pathlib import Path
import json,hashlib,shutil,tempfile
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;root=(R/'output/playwright/hunyuan-world-formal').resolve()
owner=json.loads((D/'package-owner.json').read_text('utf8'));outside=Path(owner['directory']).resolve()
assert owner['owned_by_this_batch'] and outside.parent==Path(tempfile.gettempdir()).resolve() and outside.name.startswith('llm-zero-doorway155-public-')
destination=outside/'browser-downloads';destination.mkdir(exist_ok=False);rows=[]
for name in ['downloaded-evaluation.zip','downloaded-assets.zip']:
    src=(root/name).resolve();dst=(destination/name).resolve()
    assert src.is_relative_to(root) and dst.is_relative_to(outside) and src.is_file() and not dst.exists()
    sha=hashlib.sha256(src.read_bytes()).hexdigest();shutil.move(str(src),str(dst));assert hashlib.sha256(dst.read_bytes()).hexdigest()==sha
    rows.append({'captured_at':src.relative_to(R).as_posix(),'preserved_at':str(dst),'sha256':sha})
(D/'download-relocation.json').write_text(json.dumps({'passed':True,'scope':'Only two verified downloads moved into this batch owned external test directory; screenshots remain in output/playwright','files':rows},ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print(json.dumps({'passed':True,'preserved_downloads':2}))
