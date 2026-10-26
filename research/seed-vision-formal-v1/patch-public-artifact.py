"""Refresh only the static ZIP after a design-only clarification; retain build identity."""
from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
source=R/'docs/public/labs/seed-vision/seed-vision-v1.zip';dest=R/'docs/.vitepress/dist/labs/seed-vision/seed-vision-v1.zip'
old=json.loads((D/'package-check.json').read_bytes());new=json.loads((D/'package-check-v2.json').read_bytes())
assert hashlib.sha256(dest.read_bytes()).hexdigest()==old['sha256']
assert hashlib.sha256(source.read_bytes()).hexdigest()==new['sha256']
old_evidence=json.loads((D/'final-evidence.json').read_bytes())
allowed={'labs/113-unified-multimodal/seed-vision-v1/DESIGN.md','labs/113-unified-multimodal/seed-vision-v1/reference-run/manifest.json','docs/public/labs/seed-vision/seed-vision-v1.zip'}
for row in old_evidence['final_source_files']:
    if row['path'] not in allowed:assert hashlib.sha256((R/row['path']).read_bytes()).hexdigest()==row['sha256'],row['path']
dest.write_bytes(source.read_bytes())
row={'base_production_build':'build-v3','static_public_file_only':True,'html_javascript_css_unchanged':True,
 'reason':'Clarify paired initialization within each seed; no calculation or UI change.',
 'old_zip_sha256':old['sha256'],'new_zip_sha256':new['sha256'],'bytes':new['bytes'],
 'paths':[source.relative_to(R).as_posix(),dest.relative_to(R).as_posix()],
 'not_claimed_full_rebuild_after_zip_change':True}
(D/'static-public-refresh.json').write_text(json.dumps(row,indent=2)+'\n',encoding='utf-8')
script=(D/'start-preview.ps1').read_text('utf-8').replace('preview.stdout.log','preview-v2.stdout.log').replace('preview.stderr.log','preview-v2.stderr.log').replace('preview-process.json','preview-process-v2.json')
(D/'start-preview-v2.ps1').write_text(script,encoding='utf-8')
script=(D/'check-download.py').read_text('utf-8').replace('package-check.json','package-check-v2.json').replace('download-check.json','download-check-v2.json').replace('downloaded-seed-vision.zip','downloaded-seed-vision-v2.zip')
(D/'check-download-v2.py').write_text(script,encoding='utf-8')
print(json.dumps(row))
