"""Verify the scratch tree, construct a detached byte identity ledger and check Lab94 as a worked case."""
from collections import Counter
from hashlib import sha256
from importlib import import_module
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile
import json
import os
import re
import subprocess
import sys

from part17_reader_zip import ROOT,HERE,digest,read,write

trial = import_module('source-profile-trial-20261214')
source = trial.source
bind = import_module('source-bindings-20261214')
objects = import_module('tree-objects-20261214')
sample = import_module('source-reader-sample-20261214')


def stage(dest, bound):
    store, = [d for d in dest.glob('bindings-*') if (d/'objects'/bound['tree'][:2]/bound['tree'][2:]).is_file()
              and (d/'hooks').is_dir() and (d/'index').is_file()][-1:]
    original = source.scan.inv.git('rev-parse','--path-format=absolute','--git-path','objects').decode().strip()
    obj = objects.Sandbox.__new__(objects.Sandbox)
    obj.cmd = ['git','--no-optional-locks']
    obj.env = {**os.environ,'GIT_OBJECT_DIRECTORY':str(store/'objects'),
               'GIT_ALTERNATE_OBJECT_DIRECTORIES':original,'GIT_NO_LAZY_FETCH':'1','GIT_NO_REPLACE_OBJECTS':'1',
               'GIT_INDEX_FILE':str(store/'index')}
    assert obj.git('cat-file','-t',bound['tree'])==b'tree\n'
    return obj


def summarize_logs(path):
    result = {}
    for name in ('primary','test-before','test-after'):
        report = (path/(name+'.log')).read_text(encoding='utf8')
        numbers = {k:int(v) for k,v in re.findall(r'^# (tests|pass|fail|cancelled|skipped) (\d+)$',report,re.M)}
        failures = re.findall(r'^not ok \d+ - (.+)$',report,re.M)
        assert numbers['fail'] == len(failures)
        assert numbers['cancelled'] == numbers['skipped'] == 0
        assert numbers['tests'] == numbers['pass']+numbers['fail']
        result[name] = dict(**numbers, failures=failures)
    assert result['primary']['pass'] == 703 and result['primary']['fail']==0
    assert result['test-before']['pass'] == 701 and result['test-before']['fail']==2
    assert result['test-after']['pass']==705 and result['test-after']['fail']==0
    assert 'Offline check:' in (path/'test-after.log').read_text(encoding='utf8')
    return result


def artifacts(raw, listing, base, candidate, changes):
    root = 'labs/94-task-state/results/'
    reports = [k for k in listing['active'] if k.startswith(root) and k.count('/')==4 and k.endswith('/report.json')]
    counts, samples = Counter(), {}
    for name in sorted(reports):
        assert base[name]==candidate[name]==listing['active'][name]
        before = json.loads(bind.git_data(bind.UPDATE,name))
        stats = Counter()
        ids = set()
        for record in before['artifacts']:
            path = (Path(name).parent/record['path']).as_posix()
            assert path not in ids
            ids.add(path)
            key = base[path]
            assert key==listing['active'][path]
            assert raw[key] == record['sha256'] and listing['blobs'][key]==record['bytes']
            stats['paths'] += 1
            if path not in changes:
                assert candidate[path]==key
                continue
            info = changes[path]
            assert info['original_sha256']==record['sha256'] and info['bytes']==record['bytes']
            assert info['candidate_sha256']!=record['sha256']
            stats['translated'] += 1
            if path.endswith('.stdout.bin'):
                stats['stdout'] += 1
        counts.update(stats)
        samples[Path(name).parent.name]=stats
    assert counts=={'paths':4160,'translated':622,'stdout':197}
    return dict(counts=counts,folders=samples)


def review(dest,folder):
    work = dest.parent
    assert not dest.is_relative_to(ROOT) and folder.parent==dest and not (folder/'.references').exists()
    inspected = read(work/'tree-summary.json')
    initial = read(dest/'plan.json')
    testset = read(dest/'sample.json')
    first = read(dest/'tree.json')
    bound = read(dest/'bound.json')
    assert bound['script']==digest(Path(bind.__file__))
    assert initial['script']==digest(Path(trial.__file__)) and first['script']==digest(Path(objects.__file__))
    assert testset['program']==digest(Path(sample.__file__))
    assert initial['tools']==digest(Path(trial.source_tool_paths.__file__))
    listing, hashes = trial.load(work)
    store = stage(dest,bound)
    def tree(t):
        return {name.decode():key for name,(mode,key) in store.read_tree(t).items()}
    active = tree(bind.UPDATE)
    candidate = tree(bound['tree'])
    assert active.keys()==candidate.keys() and len(active)==bound['entries']
    home = trial.prior.masks(Path(source.profile()))[0]
    revised = {k for k in candidate if active[k]!=candidate[k]}
    assert len(revised)==bound['changed']
    raw_ids = sorted({candidate[k] for k in revised} | (set(candidate.values())-hashes.keys()))
    request = ('\n'.join(raw_ids)+'\n').encode()
    raw = BytesIO(store.git('cat-file','--batch',raw=request))
    data = {}
    for key in raw_ids:
        h, kind, size = raw.readline().decode().split()
        assert kind=='blob' and h==key
        payload = raw.read(int(size))
        assert raw.read(1)==b'\n' and trial.oid(payload)==key
        assert not home.search(payload)
        if payload.startswith(b'PK\x03\x04'):
            with ZipFile(BytesIO(payload)) as archive:
                for info in archive.infolist():
                    assert not home.search(archive.read(info))
        data[key] = payload
    assert not raw.read(1)
    ledger = {}
    for name in sorted(revised):
        previous = active[name]
        old = hashes.get(previous) or sha256(bind.git_data(bind.UPDATE,name)).hexdigest()
        new = data[candidate[name]]
        assert old != sha256(new).hexdigest()
        ledger[name] = dict(original_sha256=old,candidate_sha256=sha256(new).hexdigest(),bytes=len(new))
    assert all(candidate[n]==trial.oid(data[candidate[n]]) for n in ledger)
    candidate_ids = set(candidate.values())
    for event in map(json.loads,(work/'locations.jsonl').read_bytes().splitlines()):
        if event['rule'] in ('local_profile','profile_binary'):
            assert event['object'] not in candidate_ids
    write(dest/'private-ledger.json',ledger)
    labs = artifacts(hashes,listing,active,candidate,ledger)
    notices = read(dest/'after-notices.json')
    assert len(notices['active'])==198 and len(notices['history'])==20
    assert notices['plan']==digest(folder/bind.PLAN)
    assert notices['checksums']==digest(folder/'docs/public/labs/archive-checksums.txt')
    for row in notices['active']+notices['history']:
        key = bind.PUBLIC+row['path']
        assert row['sha256'] == (ledger[key]['candidate_sha256'] if key in ledger else hashes[candidate[key]])
    assert all(bind.PUBLIC+r['path'] not in revised for r in notices['active'])
    current = {}
    for parent,dirs,files in os.walk(folder,followlinks=False):
        if Path(parent)==folder:
            dirs[:]=[d for d in dirs if d!='node_modules']
        for name in files:
            f = Path(parent)/name
            rel = f.relative_to(folder).as_posix()
            assert f.resolve().is_relative_to(folder) and trial.oid(f.read_bytes())==candidate[rel]
            current[rel.encode()] = ('100644',candidate[rel])
    assert sha256(objects.encode(current)).hexdigest()==bound['sample_hash']
    result = dict(check=digest(Path(__file__)), inspection=inspected, initial=initial, initial_tree=first,
                  test_set=testset, projection=bound, suites=summarize_logs(dest),input_identity='checked against scratch tree',
                  active_downloads=198,historical_downloads=20,changed_current_downloads=0,
                  verified_ledger_rows=len(ledger),private_ledger_digest=digest(dest/'private-ledger.json'),
                  covered=Counter(n.split('/')[0] if '/' in n else '(root)' for n in revised),
                  lab94=labs,uploaded=False)
    write(Path(__file__).with_suffix('.json'),result)
    print(len(ledger),len(current),labs['counts'],result['covered'])


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    review(*(Path(p).resolve(strict=True) for p in sys.argv[1:]))
