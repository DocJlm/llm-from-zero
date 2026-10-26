"""Preserve v1 and replace bitwise float-output checking with numeric validation."""
from pathlib import Path
import shutil
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
P=R/'labs/52-diffusion-language/cola-companion-v1'
snapshot=D/'source-v1';snapshot.mkdir(exist_ok=False)
for p in P.iterdir():
    if p.is_file():shutil.copyfile(p,snapshot/p.name)
shutil.copyfile(D/'package-check.py',D/'package-check-source-v1.py')
shutil.copyfile(D/'lab-source-lock.json',D/'lab-source-lock-before-portability.json')
shutil.copyfile(R/'research/cola-primary-v1/mechanisms-v1.json',P/'analytic-reference.json')
assert (P/'analytic-reference.sha256').resolve().parent==P.resolve()
(P/'analytic-reference.sha256').unlink()
assert (P/'PACKAGE_MANIFEST.json').resolve().parent==P.resolve()
(P/'PACKAGE_MANIFEST.json').unlink()
print('v1 preserved; reference now includes numeric values rather than only a digest')
