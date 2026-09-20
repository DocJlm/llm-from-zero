"""Freeze author candidates and the approved tiny Lab58, with research dependency."""
from pathlib import Path
import argparse,hashlib,json
ROOT=Path(__file__).resolve().parents[1]
DEST=ROOT/'research/reading/rl-foundations-course-freeze.json'
def identity(p):
    raw=p.read_bytes();return {'path':p.relative_to(ROOT).as_posix(),'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}
def main():
    p=argparse.ArgumentParser();p.add_argument('--verify',action='store_true');a=p.parse_args()
    if a.verify:
        data=json.loads(DEST.read_text(encoding='utf8'))
        for row in data['products']+data['dependencies']:assert identity(ROOT/row['path'])==row,row['path']
    else:
        assert not DEST.exists(),'Refuse to replace a completed author freeze'
        files=[]
        files.extend(p for p in (ROOT/'labs/58-policy-gradient-tree').rglob('*') if p.is_file() and '__pycache__' not in p.parts)
        files.extend(p for p in (ROOT/'research/reading/rl-foundations-drafts').glob('*.md'))
        for folder in ('research','research/reading'):
            files.extend(p for p in (ROOT/folder).glob('rl-foundations-course-*') if p.is_file() and p!=DEST)
        data={'date':'2026-09-20','status':'complete_author_candidates_and_lab_pending_root_and_site_review',
              'scope':'1101/1102; approved Lab58 6 SGD updates + 3 resume replays, 30 lab checks, 21 author checks, 121 strict/rendered math expressions',
              'products':[identity(p) for p in sorted(set(files))],
              'dependencies':[identity(ROOT/'research/reading/rl-foundations-primary-freeze.json')]}
        DEST.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    report=json.loads((ROOT/'labs/58-policy-gradient-tree/outputs/cpu-formal-v1/report.json').read_text(encoding='utf8'))
    for name,sha in report['identities'].items():assert identity(ROOT/'labs/58-policy-gradient-tree'/name)['sha256']==sha
    print(json.dumps({'status':'verified','products':len(data['products']),'dependencies':len(data['dependencies']),
                      'freeze_sha256':identity(DEST)['sha256']},ensure_ascii=False))
if __name__=='__main__':main()
