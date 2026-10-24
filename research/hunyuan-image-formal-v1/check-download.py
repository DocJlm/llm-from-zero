from pathlib import Path
import json,hashlib,zipfile
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
def sha(b):return hashlib.sha256(b).hexdigest()
meta=json.loads((D/'assets.json').read_bytes());download=R/'output/playwright/hunyuan-image-formal/downloaded-lab151.zip'
assert sha(download.read_bytes())==meta['archive']['sha256'];assert len(download.read_bytes())==meta['archive']['bytes']
accepted=json.loads((R/'research/preserve-edits-recovery-v1/package-workflow-check.json').read_bytes());records={x['path']:x for x in accepted['archive_files']};count=0;changed=[]
with zipfile.ZipFile(download) as z:
    assert len(z.namelist())==5223
    for name in z.namelist():
        assert name.startswith('151-preserve-edits/') and '..' not in Path(name).parts and not name.endswith(('.pt','.pth'))
        rel=name[len('151-preserve-edits/'):];data=z.read(name);assert data==(R/'labs/151-preserve-edits'/rel).read_bytes()
        if sha(data)!=records[rel]['sha256']:changed.append(rel)
        count+=len(data)
assert changed==['README.md']
out={'passed':True,'download':download.relative_to(R).as_posix(),'sha256':sha(download.read_bytes()),'bytes':download.stat().st_size,'members':5223,'member_bytes':count,'changed_vs_accepted_runtime_package':changed,'runtime_files_identical':True,'new_neural_calls':0,'scope':'Actual browser download matches served package; every member matches current Lab; no repeated training'}
(D/'download-check.json').write_text(json.dumps(out,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print(out)
