"""Offline dataset preparation only. Runtime never reads the combined truth file."""
from pathlib import Path
import argparse,json
from spec import canonical,digest
def rows(p):return [json.loads(x) for x in p.read_bytes().splitlines()]
def main(data,out):
    out.mkdir(parents=True,exist_ok=False);(out/'public').mkdir();(out/'private').mkdir()
    raw=(data/'manifest.json').read_bytes();m=json.loads(raw);index={r['path']:r for r in m['files']}
    for name in ['public/requests.jsonl','public/chains.jsonl','private/truth.jsonl']:
        assert digest((data/name).read_bytes())==index[name]['sha256'],name
    public=rows(data/'public/requests.jsonl');truth={r['id']:r for r in rows(data/'private/truth.jsonl')};chains=rows(data/'public/chains.jsonl');counts={}
    for split in ['train','val','test']:
        selected=[r for r in public if r['split']==split and (split=='test' or r['role']=='single')]
        targets=[truth[r['id']] for r in selected];assert all(g['split']==split for g in targets)
        for name,values in [('public',selected),('private',targets)]:
            (out/name/(split+'.jsonl')).write_bytes(b''.join(canonical(x)+b'\n' for x in values))
        counts[split]=len(selected)
    test_chains=[r for r in chains if r['split']=='test'];(out/'public/chains-test.jsonl').write_bytes(b''.join(canonical(x)+b'\n' for x in test_chains))
    assert counts=={'train':2412,'val':318,'test':399} and len(test_chains)==57
    files=[{'path':p.relative_to(out).as_posix(),'sha256':digest(p.read_bytes()),'bytes':p.stat().st_size} for p in sorted(out.rglob('*')) if p.is_file()]
    result={'schema':'preserve-edits-views-v1','source_data_manifest_sha256':digest(raw),'source_data_hint':'../data-v1','counts':counts,'test_chains':57,'files':files,'purpose':'Offline split views; no neural calls. Train/val single edits only; test includes 57 oracle-conditioned second steps. Source images remain in original data-v1.'}
    (out/'manifest.json').write_bytes(canonical(result)+b'\n');print(json.dumps(result,ensure_ascii=False))
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--data',type=Path,required=True);ap.add_argument('--out',type=Path,required=True);a=ap.parse_args();main(a.data,a.out)
