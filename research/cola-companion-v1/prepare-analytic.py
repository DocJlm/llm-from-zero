"""Reuse this book's already-checked original eleven analytic groups, byte for byte."""
from pathlib import Path
import hashlib, json
R=Path(__file__).resolve().parents[2]
D=Path(__file__).resolve().parent
P=R/'labs/52-diffusion-language/cola-companion-v1'
source=R/'research/cola-primary-v1/mechanism-checks.py'
reference=R/'research/cola-primary-v1/mechanisms-v1.json'
with (P/'analytic_checks.py').open('xb') as f:f.write(source.read_bytes())
digest=hashlib.sha256(reference.read_bytes()).hexdigest()
with (P/'analytic-reference.sha256').open('x',encoding='utf-8',newline='\n') as f:f.write(digest+'\n')
with (D/'analytic-reuse.json').open('x',encoding='utf-8',newline='\n') as f:
    json.dump({'source':source.relative_to(R).as_posix(),'source_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),
               'reference':reference.relative_to(R).as_posix(),'reference_sha256':digest,
               'groups_reused':11,'numeric_identity_checks_reused':49,'new_paper_credit':0},f,indent=2)
    f.write('\n')
print('Reused eleven original analytic groups; no additional reading credit.')
