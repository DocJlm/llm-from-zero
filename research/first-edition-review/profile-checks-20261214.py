"""Recompute local checksums as an overlay. Require a matching original file for every updated line."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import argparse
import json
import re
import subprocess

from part17_reader_zip import ROOT, HERE, digest, read, write


def verify_tables(snap, trial, dest, changes):
    root = snap/'docs/public/labs'
    totals = Counter()
    tables, edits = {}, {}
    for original in sorted(root.rglob('SHA256SUMS*.txt')):
        name = original.relative_to(snap).as_posix()
        assert (trial/name).read_bytes() == original.read_bytes()
        seen, output, changed = set(), [], []
        for line in original.read_bytes().splitlines(keepends=True):
            old, suffix = line[:64].decode(), line[64:]
            assert re.fullmatch('[0-9a-f]{64}', old) and suffix.startswith(b'  ')
            key = suffix[2:].rstrip(b'\r\n').decode()
            rel = (original.parent/key).resolve().relative_to(snap)
            assert rel not in seen
            seen.add(rel)
            assert (trial/rel).resolve().is_relative_to(trial)
            assert digest(snap/rel) == old
            new = digest(trial/rel)
            if new != old:
                assert changes[old] == new
                changed.append(rel.as_posix())
            output.append(new.encode()+suffix)
        contents = b''.join(output)
        if changed:
            path = dest/name
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open('xb') as f:
                f.write(contents)
            edits[name] = changed
            assert digest(path) != digest(original)
        else:
            assert contents == original.read_bytes()
        target = dest/name if changed else trial/name
        for line in target.read_bytes().splitlines():
            h, name_in_table = line.decode().split('  ', 1)
            assert h == digest((trial/name).parent/name_in_table)
        tables[name] = sha256(contents).hexdigest()
        totals.update(tables=1, rows=len(output), changed_tables=int(bool(changed)), changed_rows=len(changed))
    return dict(counts=totals, edits=edits,
                tables_sha256=sha256(json.dumps(tables, sort_keys=True, separators=(',',':')).encode()).hexdigest())


def routes(trial, snap):
    code = """
import { readFileSync } from 'node:fs'
import { planDownloads, verifyFile } from './scripts/stage-pages.mjs'
const spec = JSON.parse(readFileSync('./scripts/pages-downloads.json'))
const original = JSON.parse(readFileSync('../snapshot/scripts/pages-downloads.json'))
const {moves, excluded} = planDownloads('first-edition-rehearsal', spec)
for (const item of [...spec.release, ...spec.history]) {
  verifyFile(readFileSync('docs/public/'+item.path), item)
}
let refused=0
for (const item of original.release) {
  const raw = readFileSync('docs/public/'+item.path)
  try { verifyFile(raw, item) } catch { refused++ }
}
console.log(JSON.stringify({attachments:moves.size, excluded:excluded.size, stale_attachment_records:refused}))
"""
    report = json.loads(subprocess.check_output(['node','--input-type=module','-e',code], cwd=trial))
    assert report == dict(attachments=29, excluded=49, stale_attachment_records=4)
    before, after = [], []
    for directory, collection in ((snap,before),(trial,after)):
        root = directory/'docs/public'
        for row in (root/'labs/archive-checksums.txt').read_text(encoding='utf8').splitlines():
            h, name = row.split('  ')
            assert name.startswith('labs/') and name.endswith('.zip')
            assert digest(root/name) == h
            collection.append((name,h))
    assert len(before) == len(after) == len(dict(before)) == 198
    assert [name for name,h in before] == [name for name,h in after]
    report['stale_reader_records'] = sum(a!=b for a,b in zip(before,after))
    assert report['stale_reader_records'] == 16
    return report


def answer_pairs(snap, trial):
    from itertools import product
    from zipfile import ZipFile
    import sys
    lab = 'docs/public/labs/122-capability-project/capability-project-v2.zip'
    companion = 'docs/public/labs/answer-pairs/answer-pairs.zip'
    path = 'labs/122-capability-project/pair_answers.py'
    original, redacted = snap/lab, trial/lab
    old, new = digest(original), digest(redacted)
    assert old != new and digest(snap/companion) == digest(trial/companion)
    with ZipFile(snap/companion) as archive:
        source = archive.read('answer-pairs/'+path)
        record = 'answer-pairs/research/first-edition-review/part17-lab122-pairs.json'
        expected = json.loads(archive.read(record))['cases']
        assert source == (ROOT/path).read_bytes()
    assert source.count(old.encode()) == 1
    program = source.replace(old.encode(), new.encode())
    results = []
    with TemporaryDirectory(dir=trial.parent) as tmp:
        folder = Path(tmp)
        primary, check = folder/'original.py', folder/'copy.py'
        primary.write_bytes(source)
        check.write_bytes(program)

        def call(script, archive, *args):
            return subprocess.run([sys.executable,'-B','-I','-S','-X','utf8',script,archive,*args],
                                  cwd=folder, capture_output=True, timeout=30)

        mismatch = b'ValueError: expected the original Lab 122 V2 ZIP'
        for proc in (call(primary,redacted), call(check,original)):
            assert proc.returncode != 0 and proc.stderr.rstrip().endswith(mismatch)
        for method,seed,split,task in product(('full','lora'),range(17081,17084),
                                              ('train','validation','confirmation'),('copy','lookup')):
            model = f'{method}-{seed}'
            options = ('--model',model,'--split',split,'--task',task)
            a,b = call(primary,original,*options),call(check,redacted,*options)
            assert a.returncode == b.returncode == 0 and not a.stderr and not b.stderr
            output = json.loads(a.stdout)
            assert output['archive'] == old and output['model'] == model
            assert output['split'] == split and output['task'] == task
            assert output['question']['n'] > 0 and output['question']['n'] == 2*output['both']['n']
            assert a.stdout.count(old.encode()) == 1 and a.stdout.replace(old.encode(),new.encode()) == b.stdout
            results.append(output)
    assert len(results) == 36 and results == expected
    return dict(package=digest(snap/companion), original=old, copy=new, original_program=sha256(source).hexdigest(),
                trial_program=sha256(program).hexdigest(), pairs=len(results), rejected_cross_checks=2,
                saved_results_match=results == expected,
                original_results=sha256(json.dumps(results,sort_keys=True,separators=(',',':')).encode()).hexdigest(),
                sizes=sorted({(r['split'],r['task'],r['question']['n'],r['both']['n']) for r in results}))


def sources(snap, trial, changes):
    from zipfile import ZipFile
    folder = Path('docs/public/labs/157-warehouse-route')
    counts = Counter()
    overlay = {}
    for version, metadata in [('v1','source-manifest.json'),('v2','source-manifest-v2.json')]:
        archive = folder/('warehouse-source-'+version+'.zip')
        with ZipFile(snap/archive) as a, ZipFile(trial/archive) as b:
            original = a.read('SOURCE-MANIFEST.json')
            candidate = b.read('SOURCE-MANIFEST.json')
            assert original == (snap/folder/metadata).read_bytes()
            assert original == (trial/folder/metadata).read_bytes()
            assert (original == candidate) == (version=='v1')
            for row in json.loads(candidate)['files']:
                data = b.read(row['path'])
                assert row['bytes'] == len(data) and row['sha256'] == sha256(data).hexdigest()
                counts[version+'_source_files'] += 1
            if version=='v2':
                assert changes[sha256(original).hexdigest()] == sha256(candidate).hexdigest()
                overlay[(folder/metadata).as_posix()] = candidate
    for name in ('download-manifest-v2.json','download-manifest-v3.json'):
        manifest = read(trial/folder/name)
        assert manifest == read(snap/folder/name)
        for row in manifest['assets']:
            path = row['path']
            assert (snap/path).resolve().is_relative_to(snap)
            assert digest(snap/path) == row['sha256'] and (snap/path).stat().st_size == row['bytes']
            content = overlay[path] if path in overlay else (trial/path).read_bytes()
            after = sha256(content).hexdigest()
            if after != row['sha256']:
                assert changes[row['sha256']] == after
                row.update(sha256=after,bytes=len(content))
                counts['changed_asset_rows'] += 1
        for row in json.loads(json.dumps(manifest))['assets']:
            path = row['path']
            data = overlay[path] if path in overlay else (trial/path).read_bytes()
            assert len(data) == row['bytes'] and sha256(data).hexdigest() == row['sha256']
            counts['verified_asset_rows'] += 1
    assert counts == dict(v1_source_files=121, v2_source_files=122, changed_asset_rows=4, verified_asset_rows=26)
    source = read(snap/'docs/.vitepress/theme/data/visual-sequence-examples.json')['report']
    assert source['path'] == 'labs/98-visual-sequence/results/reference-v1/report.json'
    assert digest(ROOT/source['path']) == source['sha256'] and source['sha256'] in changes
    assert (ROOT/source['path']).stat().st_size == source['bytes']
    return dict(warehouse=counts, visual_sequence_original_report=True)


def run(base, trial):
    assert not base.is_relative_to(ROOT) and trial.parent == base and trial.name.startswith('trial-')
    snap = base/'snapshot'
    proof = read(base/'outer.json')
    assert proof['script'] == digest(HERE/'profile-packages-20261214.py')
    assert digest(trial/'scripts/pages-downloads.json') == proof['notices']['plan']
    changes = read(base/(trial.name+'-map.json'))
    assert len(changes) == proof['prior_digests']
    with TemporaryDirectory(dir=base) as temp:
        tables = verify_tables(snap, trial, Path(temp), changes)
    assert tables['counts']['tables'] == 62 and tables['counts']['rows'] == 2597
    hits = Counter()
    for line in (trial/'remaining.jsonl').read_bytes().splitlines():
        name, member, key = json.loads(line)
        assert key in changes
        if name in tables['edits']:
            hits['table'] += 1
        elif name.startswith('docs/.vitepress/'):
            hits['site_data'] += 1
        elif name.endswith('.zip'):
            hits['in_packages'] += 1
        else:
            hits['other'] += 1
    assert hits['table'] == tables['counts']['changed_rows']
    assert sum(hits.values()) == sum(proof['remaining']['occurrences'].values())
    print('Local tables', tables['counts'], hits, flush=True)
    plan = routes(trial,snap)
    print('Download checks', plan, flush=True)
    pairs = answer_pairs(snap,trial)
    print('Matched outputs', pairs['pairs'], flush=True)
    write(base/'checks.json',dict(outer=digest(base/'outer.json'), script=digest(Path(__file__)),
                                  tables=tables, prior_references=hits, plan=plan, answer_pairs=pairs,
                                  manifests=sources(snap,trial,changes),
                                  original_inputs_changed=False, published=False))


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('base', type=Path)
    parser.add_argument('trial', type=Path)
    args = parser.parse_args()
    run(args.base.resolve(), args.trial.resolve())
