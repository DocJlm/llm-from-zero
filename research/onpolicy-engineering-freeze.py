"""Freeze this bounded research bundle or verify it; never import external code."""
from pathlib import Path
import argparse,hashlib,json
R=Path(__file__).resolve().parents[1]
F=R/'research/reading/onpolicy-engineering-freeze.json'
def identity(p):
    b=p.read_bytes()
    return {'path':p.relative_to(R).as_posix(),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
def validate_acquisition():
    checked=0
    for p in sorted((R/'research/manifests').glob('onpolicy-engineering-*.json')):
        obj=json.loads(p.read_text(encoding='utf-8'))
        def walk(x):
            nonlocal checked
            if isinstance(x,dict):
                if {'path','sha256','bytes'}<=x.keys():
                    actual=identity(R/x['path'])
                    assert actual['sha256']==x['sha256'] and actual['bytes']==x['bytes'],x['path']
                    checked+=1
                for v in x.values():walk(v)
            elif isinstance(x,list):
                for v in x:walk(v)
        walk(obj)
    return checked
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--verify',action='store_true');args=ap.parse_args()
    historical=validate_acquisition()
    if args.verify:
        obj=json.loads(F.read_text(encoding='utf-8'))
        for rec in obj['artifacts']+obj['sources']:
            assert identity(R/rec['path'])==rec,rec['path']
        print(json.dumps({'passed':True,'artifacts':len(obj['artifacts']),'sources':len(obj['sources']),'source_bytes':sum(x['bytes'] for x in obj['sources']),'acquisition_identities_checked':historical,'freeze_sha256':hashlib.sha256(F.read_bytes()).hexdigest()},indent=2))
        return
    artifacts=[]
    for directory in ['research','research/reading','research/manifests']:
        artifacts.extend(p for p in (R/directory).glob('onpolicy-engineering-*') if p.is_file() and p!=F)
    sources=[p for p in (R/'.references/onpolicy-engineering').rglob('*') if p.is_file() and 'cookbook-git' not in p.parts]
    sources.extend(R/p for p in ['research/reading/distillation-primary-engineering-entries.md','research/reading/distillation-primary-handoff.md','.references/distillation-primary/engineering/thinkingmachines-on-policy-distillation.html'])
    ledger=json.loads((R/'research/reading/onpolicy-engineering-reading-ledger.json').read_text(encoding='utf-8'))
    checks=json.loads((R/'research/reading/onpolicy-engineering-checks.json').read_text(encoding='utf-8'))
    assert checks['all_passed'] and checks['count']==16
    obj={'schema':'onpolicy-engineering-freeze-v1','date':'2026-09-20','scope':'static primary research only; actual code and webpage ranges in reading ledger','upstream_commit':'1e53aa3d1cdd6389b3290c2574641eccc0503242','reading_summary':ledger['code_summary'],'checks':16,'acquisition_identities_checked':historical,'artifacts':[identity(p) for p in sorted(set(artifacts))],'sources':[identity(p) for p in sorted(set(sources))]}
    with F.open('x',encoding='utf-8',newline='\n') as f:json.dump(obj,f,ensure_ascii=False,indent=2);f.write('\n')
    print(json.dumps({'artifacts':len(obj['artifacts']),'sources':len(obj['sources']),'freeze_sha256':hashlib.sha256(F.read_bytes()).hexdigest()}))
if __name__=='__main__':main()
