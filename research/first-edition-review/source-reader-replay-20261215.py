"""Construct and recheck a full scratch tree and an independently verified reader subset."""
from hashlib import sha256
from importlib import import_module
from pathlib import Path
from tempfile import mkdtemp
import json
import os
import re
import subprocess
import sys

from part17_reader_zip import HERE, ROOT, digest, read, write

linked = import_module('lab-linked-outputs-20261215')
audit = linked.audit
objects, trial, bind = audit.objects, audit.trial, audit.bind
PIN = '022b97d4c03ac188a2f1e52a772011972dc27647'
FLOW = {
    'section8': '4aa677cb99a2319af4f329b249ced0cb3b99a0c9',
    'interactions': '497e1564198260df21adeaf08d161a8ac0dfe2f1',
    'formal': 'b3e431da24f3c222a139230310d7ffe975c88c42',
}
RECORDS = {f'research/flow-{name}-acceptance-v1.json': rev for name, rev in FLOW.items()}


def sha(data):
    return sha256(data).hexdigest()


def contents(store, tree, names):
    ids = {n: tree[n.encode()][1] for n in names}
    blobs = linked.get_bytes(store, ids.values())
    return {n: blobs[h] for n, h in ids.items()}


def previous_reports(store, fresh, parent, original_index):
    listing, hashes = trial.load(parent)
    sizes = listing['blobs']
    result = {}
    for name, revision in RECORDS.items():
        tree = store.read_tree(revision)
        assert tree[name.encode()] == fresh[name.encode()]
        report = json.loads(contents(store, tree, [name])[name])
        assert report['parent'] == store.git('rev-parse', revision+'^').decode().strip()
        rows = report['prior_bound_files_preserved'] + report['files']
        keys = {tree[r['path'].encode()][1] for r in rows}
        extra = keys - hashes.keys()
        if extra:
            for h, body in linked.get_bytes(store, extra).items():
                hashes[h], sizes[h] = sha(body), len(body)
        for row in rows:
            h = tree[row['path'].encode()][1]
            assert (row['sha256'], row['bytes']) == (hashes[h], sizes[h])
        index, = [r for r in rows if r['path'] == linked.INDEX]
        assert index['sha256'] == original_index
        result[name] = dict(commit=revision, preserved=len(report['prior_bound_files_preserved']),
                            files=len(report['files']), index=index['sha256'])
    return result


def rebind_plan(revised, before):
    # A retained historical package can have two byte identities and only one lesson.
    raw = json.loads(before[bind.PLAN])
    plan = json.loads(revised[bind.PLAN])
    assert raw['release'] == plan['release'] and len(plan['release']) == 29
    changed = []
    assert len(raw['history']) == len(plan['history']) == 20
    for a, b in zip(raw['history'], plan['history']):
        assert a['path'] == b['path']
        if a == b:
            continue
        name = bind.PUBLIC + b['path']
        for item, data in ((a, before[name]), (b, revised[name])):
            assert (item['sha256'], item['bytes']) == (sha(data), len(data))
        assert a['sha256'] != b['sha256'] and 'previousSha256' not in b
        b['previousSha256'] = a['sha256']
        changed.append(b)
    assert len(changed) == 4
    idx = json.loads(revised[bind.INDEX])
    entry = idx['files'][bind.PLAN]
    assert entry['reader'] == sha(revised[bind.PLAN])
    assert idx['private_trial']['pre_projection'][bind.PLAN]['reader'] == sha(before[bind.PLAN])
    revised[bind.PLAN] = bind.encode(plan)
    entry.update(reader=sha(revised[bind.PLAN]), bytes=len(revised[bind.PLAN]))
    revised[bind.INDEX] = bind.encode(idx)
    return changed


def build(dest, work):
    prior = read(HERE/'source-trial-review-20261214.json')
    bound = prior['projection']
    assert bound == read(dest/'bound.json')
    assert digest(dest/'private-ledger.json') == prior['private_ledger_digest']
    ledger = read(dest/'private-ledger.json')
    old = audit.stage(dest, bound)
    base, old_tree = old.read_tree(bound['revision']), old.read_tree(bound['tree'])
    assert sha(objects.encode(old_tree)) == bound['object_hash']
    assert base.keys() == old_tree.keys()
    assert {n.decode() for n in base if base[n] != old_tree[n]} == ledger.keys()
    scratch = Path(mkdtemp(prefix='bindings-', dir=work))
    store = objects.Sandbox(scratch)
    fresh = store.read_tree(PIN)
    orig = store.git('rev-parse', PIN+'^{tree}').decode().strip()
    store.git('read-tree', '--no-sparse-checkout', PIN)
    assert store.git('write-tree').decode().strip() == orig
    assert base.keys() <= fresh.keys()
    delta = {n.decode() for n in fresh if base.get(n) != fresh[n]}
    overlap = delta & ledger.keys()
    assert overlap == {'HANDOFF.md', 'research/PROJECT.md'}
    before = contents(store, fresh, delta | ledger.keys() | {linked.INDEX})
    revised = contents(old, old_tree, ledger)
    mask = trial.prior.masks(Path(trial.source.profile()))
    for n, entry in ledger.items():
        assert entry['candidate_sha256'] == sha(revised[n])
        if n not in overlap:
            assert entry['original_sha256'] == sha(before[n])
    replaced = {}
    for n in sorted(delta):
        value, count = trial.prior.replace_home(before[n], mask)
        if count:
            assert n in overlap and trial.prior.compare(before[n], value, mask, {}) == count
            revised[n] = value
            replaced[n] = count
    assert replaced.keys() == overlap
    assert linked.INDEX not in revised
    revised[linked.INDEX] = linked.bind_index(before[linked.INDEX], before[linked.SOLVERS],
                                              revised[linked.SOLVERS], mask)
    info = read(HERE/'lab-linked-outputs-20261215.json')['lab111']
    assert sha(revised[linked.INDEX]) == info['revised_index']
    assert sha(before[linked.INDEX]) == info['original_index']
    history = rebind_plan(revised, before)
    for n in delta | revised.keys():
        assert not mask[0].search(revised.get(n, before[n]))
    reports = previous_reports(store, fresh, dest.parent, info['original_index'])
    assert not (revised.keys() & RECORDS.keys())

    # Only write new blobs and a temporary index in the private store. No commits or refs.
    folder = scratch/'input'
    folder.mkdir()
    edits, mapping = {}, {}
    for n, body in sorted(revised.items()):
        key = trial.oid(body)
        assert key != fresh[n.encode()][1]
        edits[n.encode()] = (fresh[n.encode()][0], key)
        path = folder/key
        if not path.exists():
            path.write_bytes(body)
        mapping[n] = dict(original=sha(before[n]), candidate=sha(body), bytes=len(body))
    keys = sorted({key for _, key in edits.values()})
    paths = ''.join((folder/h).as_posix()+'\n' for h in keys).encode()
    ids = store.git('hash-object', '--no-filters', '-w', '--stdin-paths', raw=paths)
    assert ids.decode().splitlines() == keys
    store.git('update-index', '-z', '--index-info', raw=objects.encode(edits))
    tree = store.git('write-tree').decode().strip()
    current = store.read_tree(tree)
    assert current == fresh | edits
    changes = store.git('diff-tree', '-r', '-z', '--no-renames', '--name-status', orig, tree)
    rows = changes.rstrip(b'\0').split(b'\0')
    assert rows[::2] == [b'M'] * len(edits) and set(rows[1::2]) == edits.keys()
    write(work/'correspondence.json', mapping)
    summary = dict(revision=PIN, source=orig, tree=tree, object_hash=sha(objects.encode(current)),
                   prior=bound['tree'], prior_revision=bound['revision'], delta=len(delta),
                   new_paths=len(fresh)-len(base), refreshed=replaced, entries=len(current),
                   changed=len(edits), unchanged=len(fresh)-len(edits), added=0, deleted=0,
                   mapping=digest(work/'correspondence.json'), history=history, reports=reports,
                   index=mapping[linked.INDEX], solvers=mapping[linked.SOLVERS])
    write(work/'tree.json', summary)
    print(tree, summary['entries'], len(edits), len(delta), replaced, flush=True)


def select(work, tree, store, summary):
    traced = {n for f in (work/'test-inputs').glob('*.json') for n in read(f)}
    assert traced
    names = [n.decode() for n in tree]
    base = store.read_tree(summary['prior_revision'])
    files = {n for n in names if '/' not in n or base.get(n.encode()) != tree[n.encode()]
             or n.startswith(('docs/', 'scripts/', 'tests/', 'publishing/', 'licenses/', '.github/'))}
    files.update(traced | RECORDS.keys() | {linked.READER, linked.INDEX, 'research/first-edition-review/pages-payload.py'})
    index = json.loads(contents(store, tree, [linked.INDEX])[linked.INDEX])
    assert len(index['groups']) == 12
    files.update(linked.BASE + r['report'] for r in index['groups'])
    catalog = 'docs/.vitepress/theme/data/catalog.json'
    pages = json.loads(contents(store, tree, [catalog])[catalog])
    assert len(pages) == 556
    for row in pages:
        key = row.get('code')
        if key and key.encode() not in tree:
            key = next(n for n in names if n.startswith(key.rstrip('/')+'/'))
        if key:
            files.add(key)
    assert not any(n.startswith(('.references/', 'node_modules/', '.git/')) for n in files)
    return {n.encode(): tree[n.encode()] for n in files}, len(traced)


def sample(dest, work):
    summary = read(work/'tree.json')
    assert summary['revision'] == PIN and summary['mapping'] == digest(work/'correspondence.json')
    store = audit.stage(work, summary)
    tree = store.read_tree(summary['tree'])
    assert sha(objects.encode(tree)) == summary['object_hash']
    chosen, traced = select(work, tree, store, summary)
    assert read(work/'correspondence.json').keys() <= {n.decode() for n in chosen}
    source, = [d for d in dest.glob('reader-*') if d.is_dir()]
    root = work/'reader'
    root.mkdir()
    # Use a verified prior copy as a read cache. Always compare with the new tree.
    missing = []
    size = 0
    def place(n, body):
        assert trial.oid(body) == chosen[n.encode()][1]
        output = (root/n).resolve()
        assert output.is_relative_to(root)
        output.parent.mkdir(exist_ok=True, parents=True)
        with output.open('xb') as f:
            f.write(body)
        return len(body)
    for name, (_, h) in sorted(chosen.items()):
        n = name.decode()
        f = source/n
        if f.is_file() and f.resolve().is_relative_to(source):
            data = f.read_bytes()
            if trial.oid(data) == h:
                size += place(n, data)
                continue
        missing.append(n)
    for start in range(0, len(missing), 64):
        for n, body in contents(store, chosen, missing[start:start+64]).items():
            size += place(n, body)
    write(work/'sample.json', dict(paths=len(chosen), bytes=size, traced_paths=traced,
                                  all_changes=summary['changed'], hash=sha(objects.encode(chosen))))
    print('Selected', len(chosen), size, traced, flush=True)


LOOKUP = """
import {planDownloads,verifyFile} from './scripts/stage-pages.mjs'
import {readFileSync} from 'node:fs'
import assert from 'node:assert/strict'
import loader from './docs/.vitepress/theme/data/lab-downloads.data.js'
import {identifyDownload} from './docs/.vitepress/theme/utils/lab-downloads.mjs'
const manifest=JSON.parse(readFileSync('scripts/pages-downloads.json'))
const p=planDownloads('first-edition-rehearsal',manifest)
for (const row of [...manifest.history,...manifest.release]) {
  verifyFile(readFileSync('docs/public/'+row.path),row)
}
const packages=loader.load()
const hashes=new Set()
const counts={}
for (const pkg of packages) {
  for (const [type,hash] of [['current',pkg.hash],['original',pkg.original],
    ...pkg.older.map(it=>['retired',it.hash]),...pkg.inside.map(it=>['member',it.hash])]) {
    if (hash===undefined && type==='original') continue
    const record=identifyDownload(packages,hash)
    assert.equal(record.kind,type)
    assert.equal(record.pkg,pkg)
    assert(!hashes.has(hash))
    hashes.add(hash)
    counts[type]=(counts[type]||0)+1
  }
}
const aliases=manifest.history.filter(r=>r.previousSha256)
for (const entry of aliases) {
  const old=identifyDownload(packages,entry.previousSha256)
  const next=identifyDownload(packages,entry.sha256)
  assert.equal(old.kind,'retired')
  assert.equal(next.kind,'retired')
  assert.equal(old.name,entry.path.split('/').at(-1))
  assert.equal(old.pkg,next.pkg)
}
console.log(JSON.stringify({excluded:p.excluded.size,release:p.moves.size,aliases:aliases.length,
                            hashes:hashes.size,counts}))
"""


def run_reader(root, tree):
    assert digest(root/linked.READER) == linked.ENTRY
    calls = [s.split()[3:] for s in (root/linked.COURSE).read_text(encoding='utf8').splitlines()
             if s.startswith('python -X utf8 '+linked.READER)]
    assert calls == [[linked.READER], [linked.READER, '--group', 'solvers', '--failures-only'],
                     [linked.READER, '--group', 'likelihood-fp32', '--case', '1']]
    records = []
    for args in calls:
        output = subprocess.check_output([sys.executable, '-I', '-B', '-S', '-X', 'utf8', *args],
                                         cwd=root, timeout=30)
        entry = json.loads(output)
        assert entry['verified_report_files'] == 12
        assert all(entry[k] == 0 for k in ('new_checks_run', 'models_run', 'files_written'))
        records.append(entry)
    groups, failure, follow = records
    case, = failure['saved_failed_cases']
    assert case['case_number'] == 11 and case['saved_case']['passed'] is False
    assert case['saved_case']['message'] == 'expected scalar type Double but found Float'
    val = follow['saved_case']
    assert val['passed'] and val['previous_failure_preserved'] and val['old_passed_cases_rerun'] == 0
    assert val['previous_report']['sha256'] == tree['solvers']['original']
    rows = groups['groups']
    assert (len(rows), sum(g['cases'] for g in rows), sum(g['recorded_passed'] for g in rows)) == (12, 110, 109)
    return dict(calls=len(calls), verified_per_call=12, saved_cases=110, saved_passed=109,
                failed_case=case['case_number'], previous_failure_preserved=True, new_model_runs=0)


def suite(log):
    text = log.read_text(encoding='utf8')
    counts = {k:int(v) for k, v in re.findall(r'^# (tests|pass|fail|cancelled|skipped|todo) (\d+)$', text, re.M)}
    assert counts == {'tests':717, 'pass':717, 'fail':0, 'cancelled':0, 'skipped':0, 'todo':0}
    assert 'original historical ZIPs still direct readers' in text
    return counts


def inspect_files(work, root, store, tree, summary):
    chosen, traced = select(work, tree, store, summary)
    sample_info = read(work/'sample.json')
    assert sample_info['traced_paths'] == traced
    assert sample_info['hash'] == sha(objects.encode(chosen))
    assert not (root/'.references').exists() and not (root/'.git').exists()
    assert (root/'node_modules').resolve() == (ROOT/'node_modules').resolve()
    helper = b'research/first-edition-review/part17_reader_zip.py'
    assert helper not in chosen
    chosen[helper] = tree[helper]
    found = {}
    size = 0
    for folder, dirs, files in os.walk(root, followlinks=False):
        if Path(folder) == root:
            dirs[:] = [d for d in dirs if d != 'node_modules']
        assert all((Path(folder)/d).resolve().is_relative_to(root) for d in dirs)
        for name in files:
            f = Path(folder)/name
            assert f.resolve().is_relative_to(root)
            path = f.relative_to(root).as_posix().encode()
            data = f.read_bytes()
            assert path in chosen and trial.oid(data) == chosen[path][1], path
            found[path] = chosen[path]
            size += len(data)
    assert found == chosen and size == sample_info['bytes'] + (root/helper.decode()).stat().st_size
    assert len(found) == sample_info['paths'] + 1
    return dict(node=sample_info, final_paths=len(found), final_bytes=size, final_hash=sha(objects.encode(found)))


def verify(dest, work):
    summary = read(work/'tree.json')
    store = audit.stage(work, summary)
    tree = store.read_tree(summary['tree'])
    assert summary['revision'] == PIN and sha(objects.encode(tree)) == summary['object_hash']
    assert digest(work/'correspondence.json') == summary['mapping']
    fresh = store.read_tree(PIN)
    assert fresh.keys() == tree.keys()
    assert {n.decode() for n in tree if tree[n] != fresh[n]} == read(work/'correspondence.json').keys()
    root = work/'reader'
    # The Python delivery suite imports one extra file that the Node suite does not need.
    helper = 'research/first-edition-review/part17_reader_zip.py'
    extra = contents(store, tree, [helper])[helper]
    if not (root/helper).exists():
        with (root/helper).open('xb') as f:
            f.write(extra)
    assert (root/helper).read_bytes() == extra
    results = {s:suite(work/(s+'.log')) for s in ('primary', 'replay')}
    lab = run_reader(root, summary)
    lookup = json.loads(subprocess.check_output(['node', '--input-type=module', '-e', LOOKUP], cwd=root))
    assert lookup == dict(excluded=49, release=29, aliases=4, hashes=247,
                          counts=dict(current=198, original=16, retired=21, member=12))
    catalog = subprocess.check_output(['node', 'scripts/build-catalog.mjs'], cwd=root)
    assert len(read(root/'docs/.vitepress/theme/data/catalog.json')) == 556
    subprocess.run([sys.executable, '-B', '-X', 'utf8', 'scripts/experiment-notices.py',
                    '--report', str(work/'notices.json')], cwd=root, check=True)
    notices = read(work/'notices.json')
    assert len(notices['active']) == 198 and len(notices['history']) == 20
    assert notices['plan'] == digest(root/bind.PLAN)
    for row in notices['active']:
        key = (bind.PUBLIC + row['path']).encode()
        assert tree[key] == fresh[key]
    for path, entry in read(root/bind.INDEX)['files'].items():
        assert digest(root/path) == entry['reader'] and (root/path).stat().st_size == entry['bytes'], path
    tests = subprocess.run([sys.executable, '-B', '-X', 'utf8', '-m', 'unittest', 'discover', '-s', 'publishing'],
                           cwd=root, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    (work/'delivery.log').write_bytes(tests.stdout)
    assert tests.returncode == 0 and b'Ran 19 tests' in tests.stdout and tests.stdout.strip().endswith(b'OK')
    inspected = inspect_files(work, root, store, tree, summary)
    result = dict(script=digest(Path(__file__)), projection=summary, sample=inspected, suites=results,
                  lab111=lab, catalog=556, publishing_tests=19, lookup=lookup,
                  active_unchanged=198, history_checked=20, changed_history=4,
                  created_commit_in_scratch=False, published=False)
    write(Path(__file__).with_suffix('.json'), result)
    print(catalog.decode().strip(), inspected, lookup, lab)


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    action, dest, work = sys.argv[1:]
    dest, work = (Path(p).resolve(strict=True) for p in (dest, work))
    assert not any(p.is_relative_to(ROOT) for p in (dest, work))
    assert not work.is_relative_to(dest) and not dest.is_relative_to(work)
    {'build':build, 'sample':sample, 'verify':verify}[action](dest, work)
