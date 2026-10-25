from pathlib import Path
import hashlib,json,zipfile
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent
spec=json.loads((D/'package-manifest.json').read_text('utf8'));p=R/'output/playwright/hunyuan-3d-formal/downloaded-lab154.zip'
assert hashlib.sha256(p.read_bytes()).hexdigest()==spec['archive_sha256']
with zipfile.ZipFile(p) as z:
    names=z.namelist();assert len(names)==len(set(names))==spec['member_count'];assert z.testzip() is None
    for row in spec['members']:assert hashlib.sha256(z.read('154-star-surface/'+row['path'])).hexdigest()==row['sha256']
result={'passed':True,'downloaded_bytes':p.stat().st_size,'sha256':spec['archive_sha256'],'unique_members':len(names),'all_member_hashes_match':True}
(D/'download-check.json').write_text(json.dumps(result,indent=2)+'\n','utf8');print(json.dumps(result))
