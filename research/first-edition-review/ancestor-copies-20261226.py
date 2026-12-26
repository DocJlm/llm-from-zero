"""Derive private alternatives for obsolete files only. No Git write commands, no URL requests."""
from collections import Counter, defaultdict
from hashlib import sha256
from importlib import import_module
from io import BytesIO
from pathlib import Path
from tempfile import mkdtemp
from zipfile import ZipFile
import json
import sys

from part17_reader_zip import HERE, digest, read, write

history = import_module('history-presence-20261226')
trial = import_module('source-profile-trial-20261214')
reference = import_module('reference-queries-20261214')
SELF = Path(__file__).resolve()


def update_query(raw, name, item):
    assert reference.info(raw)==item['before']
    lines = name.endswith('.jsonl')
    key = 'target' if lines else 'final_url'
    edited,changed = raw,0
    for row in reference.records(raw,lines):
        value = row.get(key)
        if value and reference.filtered_reference(value)!=value:
            clean = reference.url_fields(**{key:value})
            edited = reference.edit(edited,{key:value},clean,lines)
            changed += 1
    assert changed==item['fields'] and reference.info(edited)==item['after']
    return edited,dict(query_fields=changed)


def review_archive(raw, chains, mask, encodings):
    assert chains and all(len(chain)==1 for chain in chains)
    edited,tally = trial.archive(raw,chains,mask)
    with ZipFile(BytesIO(raw)) as a, ZipFile(BytesIO(edited)) as b:
        assert not b.testzip() and a.comment==b.comment and a.namelist()==b.namelist()
        altered = {name for name in a.namelist() if a.read(name)!=b.read(name)}
        direct = {chain[0] for chain in chains}
        affected = {name for name in a.namelist() if history.matches(a.read(name),encodings)}
        assert direct==affected and direct<=altered
        assert len(altered)==tally['digest_only_members']+tally['path_members']
        assert len(a.namelist())==len(altered)+tally['unchanged_members']
        for name in a.namelist():
            assert not history.matches(b.read(name),encodings)
            assert a.getinfo(name).file_size==b.getinfo(name).file_size
    return edited,tally


def run(private):
    work,steps,listing,changes = history.prepare(private)
    receipt = read(work/'collector.json')
    assert receipt['code']==digest(Path(history.__file__)) and receipt['changes']==changes
    assert receipt['findings_sha256']==digest(work/'positions.jsonl')
    active = set(listing['active'].values())
    targets = defaultdict(list)
    for row in (work/'positions.jsonl').read_bytes().splitlines():
        event = json.loads(row)
        if event['oid'] not in active:
            assert event['group'] in ('profile','former_query_file')
            targets[event['oid']].append(event)
    assert len(targets)==218
    names = defaultdict(set)
    for path,versions in listing['seen'].items():
        for h in versions & targets.keys():
            names[h].add(path)
    assert all(len(names[h])==1 for h in targets)
    requested = {h:listing['blobs'][h] for h in sorted(targets)}
    queries = {r['path']:r for r in history.scan.fixed_json(listing,history.QUERIES)['files']}
    home = history.source.profile()
    mask = trial.prior.masks(Path(home))
    encodings = history.variants(history.scan.local_paths(home))
    dest = Path(mkdtemp(prefix='ancestors-',dir=private))
    originals, replacements = {}, {}
    stats, kinds, ledger = defaultdict(Counter),Counter(),{}
    for oid,kind,raw in history.scan.batch(dest,dict(commits=[],blobs=requested)):
        assert kind=='blob'
        name, = names[oid]
        events = targets[oid]
        if name in queries:
            assert len(events)==1 and events[0]['group']=='former_query_file'
            after,tally = update_query(raw,name,queries[name])
            assert trial.oid(after)==listing['active'][name]
            group = 'query'
        elif name in ('HANDOFF.md','research/PROJECT.md'):
            assert len(events)==1 and not events[0]['member']
            after,n = trial.prior.replace_home(raw,mask)
            assert n and trial.prior.compare(raw,after,mask,{})==n
            assert raw.decode().count('\n')==after.decode().count('\n')
            tally = dict(paths=n)
            group = 'markdown'
        else:
            assert name.startswith('docs/public/labs/') and name.endswith('.zip')
            after,tally = review_archive(raw,[r['member'] for r in events],mask,encodings)
            group = 'archive'
        assert after!=raw and not history.matches(after,encodings)
        candidate = trial.oid(after)
        assert candidate not in targets
        with (dest/oid).open('xb') as f:
            f.write(after)
        assert (dest/oid).read_bytes()==after
        originals[oid] = sha256(raw).hexdigest()
        replacements[oid] = sha256(after).hexdigest()
        ledger[oid] = dict(path=name,kind=group,updated=candidate,old=originals[oid],new=replacements[oid],
                           before=len(raw),after=len(after),counts=tally)
        kinds[group] += 1
        stats[group].update(tally)
        stats[group].update(before=len(raw),after=len(after))
    assert ledger.keys()==targets.keys()
    assert not set(originals.values()) & set(replacements.values())
    assert kinds==dict(query=6,markdown=198,archive=14)
    assert stats['query']['query_fields']==7 and stats['archive']['path_members']==40
    for oid,entry in ledger.items():
        assert digest(dest/oid)==entry['new']
    write(dest/'mapping.json',ledger)
    report = dict(revision=history.PIN,program=digest(SELF),positions=receipt['findings_sha256'],
                  helpers={Path(m.__file__).name:digest(Path(m.__file__)) for m in
                           (history,trial,trial.prior,reference,import_module('reference_url_evidence'))},
                  originals=len(ledger),distinct_pathnames=len(set(row['path'] for row in ledger.values())),
                  different_replacements=len(set(replacements.values())),kinds=kinds,counts=stats,
                  mapping=digest(dest/'mapping.json'),published=False,git_changes=False)
    write(SELF.with_suffix('.json'),report)
    print(dest.name,report['kinds'],report['counts'],report['different_replacements'])


if __name__=='__main__':
    if not __debug__ or len(sys.argv)!=2:
        raise SystemExit('Expected a private directory and enabled assertions')
    run(Path(sys.argv[1]).resolve(strict=True))
