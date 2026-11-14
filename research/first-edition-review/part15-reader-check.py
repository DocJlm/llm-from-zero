"""Compare a reader's nine completed runs with their in-package reference reports."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
VOLATILE = {'created_utc','started_utc','elapsed_seconds','artifacts'}


def read(path):
    return json.loads(path.read_bytes())


def observe(work):
    rows = {}
    for n in range(84,93):
        lab = next((work/'labs').glob(f'{n}-*'))
        old_dir, new_dir = [lab/'results'/name for name in ['reference-v1','my-run']]
        old, new = [read(d/'report.json') for d in (old_dir,new_dir)]
        assert old.keys() == new.keys(), n
        fields = sorted(old.keys()-VOLATILE-{'stats'})
        assert all(old[k]==new[k] for k in fields), n
        if 'stats' in new:
            assert all(old['stats'][k]==v for k,v in new['stats'].items() if not k.endswith('seconds')), n
        checked, different = 0, []
        artifacts = list(new.get('artifacts',[]))
        if n == 84:
            artifacts.extend(dict(path=r['messages_file'],bytes=r['messages_json_bytes'],sha256=r['messages_sha256'])
                             for r in new['variants'])
            artifacts.extend(dict(path=r['snapshot_file'],bytes=r['bytes'],sha256=r['sha256'])
                             for r in new['source_files'])
        for r in artifacts:
            name = r.get('path') or r['file']
            f = work/name if name.startswith('labs/') else new_dir/name
            raw = f.read_bytes()
            assert len(raw)==r['bytes'] and sha256(raw).hexdigest()==r['sha256'], name
            rel = f.relative_to(new_dir)
            if raw != (old_dir/rel).read_bytes():
                different.append(rel.as_posix())
            checked += 1
        rows[n] = dict(fields_equal=fields,artifacts_verified=checked,files_differing_from_reference=different,
                       reference_report_sha256=sha256((old_dir/'report.json').read_bytes()).hexdigest(),
                       run_report_sha256=sha256((new_dir/'report.json').read_bytes()).hexdigest())
        if n in [89,90]:
            rows[n]['execution_counts']={k:v for k,v in new['stats'].items() if not k.endswith('seconds')}
        if n==90:
            bindings=read(lab/'upstream-bindings.json')['bindings']
            for row in bindings:
                raw=(new_dir/'inputs/upstream'/row['path']).read_bytes()
                assert len(raw)==row['bytes'] and sha256(raw).hexdigest()==row['sha256'],row['path']
            rows[n]['upstream_copies_verified']=len(bindings)
    return rows


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('reader_dir',type=Path)
    args=parser.parse_args()
    print(json.dumps(observe(args.reader_dir),indent=2))
