"""Exercise three companion ZIPs in isolation without their parent archives or old checkpoints."""
from hashlib import sha256
from pathlib import Path
from tempfile import mkdtemp
from zipfile import ZipFile
import argparse
import json
import os
import subprocess
import sys

from part17_reader_zip import ROOT,HERE,digest,read,write

NAMES = ('cpu-pair','paragraph-coverage','project-walk')
CPU = 'labs/121-small-lm-project'
PAR = 'labs/123-assistant-research'
WALK = 'labs/124-research-reporting/project-walk'


def datahash(value):
    return sha256(json.dumps(value, ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest()


def prepare(base, trial, root):
    snapshot = base/'snapshot'
    paths = {}
    for home in (snapshot, trial):
        chart = home/'docs/public/labs/archive-checksums.txt'
        rows = {p:h for h,p in (line.split('  ') for line in chart.read_text().splitlines())}
        assert len(rows) == 198
        for name in NAMES:
            rel = f'labs/{name}/{name}.zip'
            path = home/'docs/public'/rel
            assert digest(path) == rows[rel] == paths.setdefault(name,rows[rel])
    info = {}
    for name in NAMES:
        path = snapshot/'docs/public/labs'/name/(name+'.zip')
        with ZipFile(path) as archive:
            assert len(archive.namelist()) == len(set(archive.namelist()))
            for member in archive.namelist():
                group, rel = member.split('/',1)
                assert group == name and not rel.lower().endswith(('.pt','.zip','.pkl','.bin'))
                dest = (root/member).resolve()
                assert dest.is_relative_to(root/name)
                raw = archive.read(member)
                if rel != 'START.txt':
                    assert raw == (ROOT/rel).read_bytes()
                dest.parent.mkdir(exist_ok=True, parents=True)
                with dest.open('xb') as f:
                    f.write(raw)
            info[name] = dict(archive=paths[name],members=len(archive.namelist()))
    write(root/'inputs.json',info)


def train(root, python):
    home = root/'cpu-pair'
    env = {k:v for k,v in os.environ.items() if k not in ('PYTHONPATH','PYTHONHOME')}
    env.update(CUDA_VISIBLE_DEVICES='',MKL_NUM_THREADS='1',OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1')
    code = ('import json,sys,torch,numpy; from pathlib import Path; '
            'assert Path(torch.__file__).resolve().is_relative_to(Path(sys.prefix).resolve()); '
            'print(json.dumps([sys.version.split()[0], torch.__version__, numpy.__version__]))')
    versions = json.loads(subprocess.check_output([python,'-E','-B','-c',code], cwd=home, env=env, timeout=120))
    assert versions[1] == '2.7.1+cpu'
    print('Runtime', versions, flush=True)
    with (root/'run.log').open('xb') as log:
        p = subprocess.run([python,'-E','-B','-X','utf8',CPU+'/run_cpu_pair.py','--output','my-pair'],
                           cwd=home, env=env, stdout=log, stderr=subprocess.STDOUT, timeout=1200)
    assert p.returncode == 0
    write(root/'versions.json',versions)
    print('CPU pair finished', flush=True)


def check_sources(root, trial):
    snap = trial.parent/'snapshot'
    locked = read(root/'project-walk'/WALK/'sources.json')['archives']
    stage = read(root/'cpu-pair'/CPU/'results/ddp-cpu-v2/stage.json')
    questions = read(root/'paragraph-coverage'/PAR/'paragraphs.json')
    assert locked['assistant-research-v1']['sha256'] == questions['archive']
    locked['small-lm-project-v3'] = dict(path='labs/121-small-lm-project/small-lm-project-v3.zip',
                                        sha256=stage['v3'], members={CPU+'/'+k:v for k,v in stage['from_v3'].items()})
    result = {}
    for name, rec in sorted(locked.items()):
        rel = Path('docs/public')/rec['path']
        assert digest(snap/rel) == rec['sha256']
        different = digest(trial/rel) != rec['sha256']
        assert different == (name in {'small-lm-project-v3','capability-project-v2','assistant-research-v1'})
        with ZipFile(snap/rel) as before, ZipFile(trial/rel) as after:
            for member,h in rec['members'].items():
                raw = before.read(member)
                assert sha256(raw).hexdigest() == h and raw == after.read(member)
                if name == 'small-lm-project-v3':
                    assert (root/'cpu-pair'/member).read_bytes() == raw
        result[name] = dict(original=rec['sha256'], changed_zip=different, same_members=len(rec['members']))
    assert sum(item['same_members'] for item in result.values()) == 71
    return result


def replay(root):
    def invoke(name, entry, *opts):
        p = subprocess.run([sys.executable,'-I','-B','-S','-X','utf8',entry,*opts],
                           cwd=root/name, capture_output=True, timeout=60)
        assert p.returncode == 0 and not p.stderr
        return json.loads(p.stdout)

    def walk(part):
        return invoke('project-walk', WALK+'/walk.py', '--part', part)

    def paragraphs(*opts):
        return invoke('paragraph-coverage',PAR+'/track_paragraphs.py',*opts)

    all_results = walk('all')
    for part in ('steps','groups','coverage','review','saved_counts','insufficient'):
        assert all_results[part] == walk(part)
    assert sum(all_results['saved_counts'].values()) == 1120
    coverage = all_results['coverage']
    totals = {}
    for split, rows in coverage['totals'].items():
        actual = paragraphs('--split',split)
        for policy,row in rows.items():
            assert actual[policy]['complete'] == [row['complete'],row['n']]
            assert actual[policy]['hits'] == [row['requirements']-row['missing'],row['requirements']]
        totals[split] = actual
    assert set(totals) == {'all','development','confirmation'}
    uses = paragraphs('--paragraph','p01a:r2:c2')
    steps = paragraphs('--question','P01-comparison')
    for policy in ('atomic','adjacent'):
        assert uses[policy]['uses'] and steps[policy]['steps']
    return dict(project_walk=datahash(all_results), counts=all_results['saved_counts'],
                saved_total=1120, compared_cli_parts=6, question_sets=totals,
                paragraph_example=datahash(uses), question_example=datahash(steps))


def audit(root):
    out = root/'cpu-pair/my-pair'
    stored = root/'cpu-pair'/CPU/'results/ddp-cpu-v2'
    result = read(out/'audit.json')
    reference = read(stored/'audit.json')
    assert result['passed'] and not result['GPU_executed'] and not result['public_research_scored']
    assert result['new_updates'] == 8 and result['new_target_presentations'] == 512
    assert all(result['state_comparisons'].values())
    checks = read(out/'boundaries.json')
    assert [x['step'] for x in checks] == [2,4]
    for a,b in zip(checks,read(stored/'boundaries.json'),strict=True):
        assert a['equal'] == b['equal'] and len(a['equal']) == 9 and all(a['equal'].values())
    same = {}
    for name in ('continuous','prefix','resumed'):
        a,b = [read(p/name/'run.json') for p in [stored,out]]
        assert a.keys() == b.keys() and 'segment_seconds_by_rank' in a
        assert b['new_target_presentations'] == 64*b['new_updates']
        assert b['history'][-1]['target_presentations'] == 64*b['completed_updates']
        same[name] = {k:a[k]==b[k] for k in a if k != 'segment_seconds_by_rank'}
        assert all(same[name].values())
    return dict(runtime=read(root/'versions.json'), steps=result['new_updates'],
                presentations=result['new_target_presentations'], gpu=False, state_checks=result['state_comparisons'],
                boundaries={str(x['step']):x['equal'] for x in checks}, matches_stored_run=same,
                max_abs=result['first_gradient_max_abs'],
                gradient_matches_reference=result['first_gradient_max_abs']==reference['first_gradient_max_abs'])


def analyze(root, trial):
    source = read(trial.parent/'outer.json')
    assert source['notices']['checksums'] == digest(trial/'docs/public/labs/archive-checksums.txt')
    info = read(root/'inputs.json')
    for name in NAMES:
        assert info[name]['archive'] == digest(trial/'docs/public/labs'/name/(name+'.zip'))
        with ZipFile(trial/'docs/public/labs'/name/(name+'.zip')) as z:
            for key in z.namelist():
                assert (root/key).read_bytes() == z.read(key)
    answers = replay(root)
    print('Replayed',answers['saved_total'],'saved answers and matched all three splits')
    records = check_sources(root,trial)
    print('Checked original identities and matching members')
    result = dict(script=digest(Path(__file__)), parent=digest(trial.parent/'outer.json'),
                  inputs=info, sources=records, cpu=audit(root), exercises=answers, published=False)
    write(root/'summary.json',result)
    print('Compared both CPU boundaries')


def main():
    if not __debug__:
        raise RuntimeError('Assertions required')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('trial', type=Path)
    parser.add_argument('--python', type=Path)
    parser.add_argument('--training-only', action='store_true')
    parser.add_argument('--resume', type=Path)
    args = parser.parse_args()
    trial = args.trial.resolve()
    base = trial.parent
    assert trial.name.startswith('trial-') and not base.is_relative_to(ROOT)
    if args.resume:
        root = args.resume.resolve()
        assert root.parent == base and root.name.startswith('aux-')
    else:
        root = Path(mkdtemp(dir=base,prefix='aux-'))
        print('Replay',root.name,flush=True)
        prepare(base,trial,root)
        train(root,args.python.resolve())
    if not args.training_only:
        analyze(root,trial)


if __name__ == '__main__':
    main()
