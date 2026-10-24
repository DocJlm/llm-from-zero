from pathlib import Path
import hashlib,json,urllib.request,zipfile
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
def sha(b):return hashlib.sha256(b).hexdigest()
assets=json.loads((D/'assets.json').read_bytes());download=R/'output/playwright/hunyuan-video-formal/downloaded-lab152.zip'
assert sha(download.read_bytes())==assets['archive']['sha256']
expected=json.loads((R/'research/turning-boat-recovery-v1/lab-file-index.json').read_bytes())
with zipfile.ZipFile(download) as z:
    assert len(z.namelist())==len(expected)==19382
    assert len(z.namelist())==len(set(z.namelist()))
    for r in expected:
        name=r['path'].removeprefix('labs/')
        raw=z.read(name);assert len(raw)==r['bytes'] and sha(raw)==r['sha256'],name
        assert '.pt' not in Path(name).name
base='http://127.0.0.1:4212/llm-from-zero/labs/152-turning-boat/'
checked=[]
for r in assets['assets']:
    with urllib.request.urlopen(base+r['path'],timeout=30) as response:
        raw=response.read();assert response.status==200
    assert len(raw)==r['bytes'] and sha(raw)==r['sha256'],r['path'];checked.append(r['path'])
with urllib.request.urlopen(base+'SHA256SUMS.txt',timeout=30) as response:
    assert response.read()==(R/'docs/public/labs/152-turning-boat/SHA256SUMS.txt').read_bytes()
report={'passed':True,'actual_browser_download':download.relative_to(R).as_posix(),'archive_sha256':sha(download.read_bytes()),'members_read_and_hashed':19382,'payload_bytes':sum(r['bytes'] for r in expected),'HTTP_assets_checked':len(checked)+1,'Lab_sources_or_results_changed':False,'tensor_containers_in_download':0,'checked_assets':checked}
(D/'download-check.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print({k:v for k,v in report.items() if k!='checked_assets'})
