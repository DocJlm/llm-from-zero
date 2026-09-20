"""Read-only integrity check; this does not upgrade any reading status."""
from pathlib import Path
import hashlib
import json

ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT/'.references/selective-state'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    identity=ROOT/'research/manifests/selective-state-sources.json'
    validation=json.loads((ROOT/'research/manifests/selective-state-reading-validation.json').read_text(encoding='utf-8'))
    assert sha(identity)==validation['source_manifest_sha256']
    manifest=json.loads(identity.read_text(encoding='utf-8'))
    checked=[]
    def check(p,h):
        assert sha(p)==h,p
        checked.append(p.relative_to(ROOT).as_posix())
    for r in validation['records']:check(ROOT/r['path'],r['sha256'])
    for paper in manifest['papers']:
        folder=BASE/'papers'/paper['name']
        check(folder/'source.pdf',paper['pdf_sha256'])
        for p in paper['pages']:
            n=p['physical_page']
            check(folder/f'page-{n:03d}.txt',p['text_sha256'])
            check(folder/f'page-{n:02d}.png',p['png_sha256'])
    repo=BASE/'repos/mamba/8ffd905c91d207f5c0cc84fc2a2fb748655094f0'
    for r in manifest['repository']['files']:check(repo/r['path'],r['sha256'])
    result={'scope':'Root verifies the supplied frozen research identities only; original full reading belongs to the credited researcher.',
        'status':'passed','files_checked':len(checked),'paths':checked,
        'root_actual_reading':[
            {'path':'research/reading/selective-state-mamba-primary.md','scope':'full notes, not full original paper'},
            {'path':'research/reading/selective-state-mamba2-primary.md','scope':'full notes, not full original paper'},
            {'path':'research/reading/selective-state-code-review.md','scope':'full notes'},
            {'path':'research/reading/selective-state-910-design-notes.md','scope':'full design'},
            {'path':'.references/selective-state/papers/mamba-v2','scope':'text pages3,27; PNG27'},
            {'path':'.references/selective-state/papers/mamba2-v1','scope':'text pages21,50; PNG50'},
            {'path':str((repo/'mamba_ssm/modules/ssd_minimal.py').relative_to(ROOT)),'scope':'full file, static only'},
            {'path':str((repo/'mamba_ssm/ops/selective_scan_interface.py').relative_to(ROOT)),'scope':'lines91–157, selective_scan_ref only; static only'}],
        'observations':['Exact ZOH theorem differs from the code Delta B x input term.',
            'Listing/minimal inter-chunk square matrix cannot by itself prove linear total work at fixed chunk length.',
            'MQAR printed 4*2^18*8 does not equal2^28; no unreported multiplier is invented.'],
        'upstream_executed':False}
    with (ROOT/'research/reading/selective-state-root-check.json').open('x',encoding='utf-8') as f:json.dump(result,f,ensure_ascii=False,indent=2)
    print(json.dumps({'status':result['status'],'files_checked':len(checked)},ensure_ascii=False))
if __name__=='__main__':main()
