"""Freeze / verify only this research package; never changes upstream snapshots."""
from pathlib import Path
import argparse, hashlib, json

ROOT=Path(__file__).resolve().parents[1]
TARGET=ROOT/'research/reading/rl-foundations-primary-freeze.json'
def identity(path):
    raw=path.read_bytes()
    return {'path':path.relative_to(ROOT).as_posix(),'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}
def check(item):
    actual=identity(ROOT/item['path'])
    assert actual==item,(item,actual)

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--verify',action='store_true');args=parser.parse_args()
    if args.verify:
        data=json.loads(TARGET.read_text(encoding='utf8'))
        for item in data['products']+data['cached_sources']:check(item)
    else:
        assert not TARGET.exists(), 'Refuse overwrite; existing freeze must be reviewed explicitly'
        paths=[]
        for folder in ('research','research/reading','research/manifests'):
            paths.extend(p for p in (ROOT/folder).glob('rl-foundations-primary-*') if p.is_file())
        products=[identity(p) for p in sorted(paths) if p!=TARGET]
        sources=[identity(p) for p in sorted((ROOT/'.references/rl-foundations-primary').rglob('*')) if p.is_file()]
        data={'date':'2026-09-20','status':'research_complete_pending_root_review_not_chapter_acceptance',
              'scope':'REINFORCE 28 pages; PPO v2 12 pages; 5 fixed Spinning Up files / 1246 lines; 27 original arithmetic checks / 10 finite-difference coordinates; no training',
              'products':products,'cached_sources':sources}
        TARGET.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    report=json.loads((ROOT/'research/reading/rl-foundations-primary-arithmetic.json').read_text(encoding='utf8'))
    assert report['count']==27 and all(x['passed'] for x in report['checks'])
    assert report['plan_sha256']==identity(ROOT/'research/reading/rl-foundations-primary-check-plan.md')['sha256']
    assert report['script_sha256']==identity(ROOT/'research/rl-foundations-primary-arithmetic.py')['sha256']
    print(json.dumps({'products':len(data['products']),'cached_sources':len(data['cached_sources']),
                      'arithmetic_checks':report['count'],'freeze_sha256':identity(TARGET)['sha256'],'status':'verified'},ensure_ascii=False))
if __name__=='__main__':main()
