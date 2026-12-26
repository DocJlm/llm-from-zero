"""Recompute original and proposed tree IDs without creating any Git objects, commits or refs."""
from collections import Counter, defaultdict
from hashlib import sha1, sha256
from importlib import import_module
from pathlib import Path
from tempfile import mkdtemp
import json
import sys

from part17_reader_zip import HERE, read, write, digest

ancestor = import_module('ancestor-copies-20261226')
history = ancestor.history
trial = ancestor.trial
SELF = Path(__file__).resolve()


def bind(mapping, old, data, origin):
    identity = dict(oid=trial.oid(data),sha256=sha256(data).hexdigest(),bytes=len(data),origin=origin)
    assert old!=identity['oid']
    if old in mapping:
        assert identity==mapping[old]
    else:
        mapping[old]=identity


def safe_bytes(raw, names, encodings, *, depth=0):
    assert not history.matches(raw,encodings)
    fmt = history.scan.archive_type(names,raw)
    if not fmt:
        return 0
    assert depth<7
    count = 0
    for name,n,member in history.scan.entries(fmt,raw):
        assert n==len(member) and not history.matches(name.encode(),encodings)
        count += 1 + safe_bytes(member,[name],encodings,depth=depth+1)
    return count


def bindings(private, work, inputs, output, files):
    receipt = read(work/'collector.json')
    assert receipt['code']==digest(Path(history.__file__))
    assert receipt['findings_sha256']==digest(work/'positions.jsonl')
    past = read(HERE/'ancestor-copies-20261226.json')
    assert past['program']==digest(Path(ancestor.__file__))
    assert past['revision']==history.PIN and past['positions']==receipt['findings_sha256']
    assert digest(inputs/'mapping.json')==past['mapping']
    old = read(inputs/'mapping.json')
    prior = read(HERE/'source-reader-replay-20261215.json')['projection']
    assert prior==read(files/'tree.json')
    assert digest(files/'correspondence.json')==prior['mapping']
    ledger = read(files/'correspondence.json')
    assert len(ledger)==prior['changed']==1333
    raw_dir, = (p/'input' for p in files.glob('bindings-*') if (p/'input').is_dir())
    pool = {digest(p):p for p in raw_dir.iterdir()}
    active = set(output['active'].values())
    locations = [json.loads(l) for l in (work/'positions.jsonl').read_bytes().splitlines()]
    tagged = {r['oid'] for r in locations if r['group'] in ('profile','former_query_file')}
    assert tagged-active == old.keys()
    home = history.source.profile()
    mask = trial.prior.masks(Path(home))
    encodings = history.variants(history.scan.local_paths(home))
    chosen = defaultdict(list)
    for name in ledger:
        chosen[output['active'][name]].append(name)
    changed = history.recovery.git(private/'recovered.git','diff','--name-only','-z',
                                   prior['revision'],history.PIN).rstrip(b'\0').decode().split('\0')
    assert ledger.keys() & set(changed)=={'HANDOFF.md'}
    mapping, counts = {},Counter()
    dest = Path(mkdtemp(prefix='trees-',dir=private))
    wanted = {h:output['blobs'][h] for h in chosen}
    for h,kind,raw in history.scan.batch(dest,dict(commits=[],blobs=wanted)):
        assert kind=='blob'
        for name in chosen[h]:
            record = ledger[name]
            if name=='HANDOFF.md':
                body,n = trial.prior.replace_home(raw,mask)
                assert n==trial.prior.compare(raw,body,mask,{}) and n>0
                counts['refreshed_mentions'] += n
                counts['refreshed'] += 1
            else:
                assert sha256(raw).hexdigest()==record['original']
                path = pool[record['candidate']]
                body = path.read_bytes()
                assert trial.oid(body)==path.name and sha256(body).hexdigest()==record['candidate']
                assert len(body)==record['bytes']
                counts['bound_to_previous_trial'] += 1
            bind(mapping,h,body,'profile' if h in tagged else 'linked')
            if name==chosen[h][0]:
                counts['checked_members'] += safe_bytes(body,chosen[h],encodings)
                with (dest/h).open('xb') as f:
                    f.write(body)
            counts['tip_paths'] += 1
    assert tagged&active <= mapping.keys() and not old.keys()&mapping.keys()
    for h,entry in old.items():
        body = (inputs/h).read_bytes()
        assert sha256(body).hexdigest()==entry['new'] and trial.oid(body)==entry['updated']
        counts['checked_members'] += safe_bytes(body,[entry['path']],encodings)
        bind(mapping,h,body,'past_'+entry['kind'])
    assert tagged<=mapping.keys() and not {r['oid'] for r in mapping.values()}&mapping.keys()
    unmodified = {r['oid'] for r in locations if r['group'] not in ('profile','former_query_file')}
    assert unmodified.isdisjoint(mapping)
    write(dest/'mapping.json',mapping)
    assert all(digest((inputs if h in old else dest)/h)==row['sha256'] for h,row in mapping.items())
    print('Mappings checked',len(mapping),dict(counts),dest.name,flush=True)
    return dest,mapping,counts


def tree_id(parts):
    raw = b''.join(parts)
    return sha1(b'tree '+str(len(raw)).encode()+b'\0'+raw).digest()


def rebuild(steps, mapping, roots):
    # Sort directories as their names with a trailing slash. Only a changed directory and
    # its ancestors require a new tree. Check the original tree ID at every single step.
    folders, results = {():{}},[]
    by_id = {bytes.fromhex(h):bytes.fromhex(v['oid']) for h,v in mapping.items()}
    used, unique, actual, renamed = set(),set(),set(),set()
    oldids, distinct, revisions = set(),{},Counter()
    for rev,edits in steps:
        dirty = set()
        for name,_,old,mode,new in edits:
            path = tuple(name.encode().split(b'/'))
            parent,leaf = path[:-1],path[-1]
            for j in range(len(path)):
                key = path[:j]
                dirty.add(key)
                folders.setdefault(key,{})
            folder = folders[parent]
            if old==history.ZERO:
                assert leaf not in folder
            else:
                assert folder.pop(leaf)[1].hex()==old
            if new!=history.ZERO:
                blob = bytes.fromhex(new)
                folder[leaf]=(mode.encode()+b' '+leaf+b'\0',blob,by_id.get(blob,blob))
                if blob in by_id:
                    used.add(new)
                    unique.add((name,new))
                    actual.add(name)
                    renamed.add((name,mapping[new]['origin']))
        for key in sorted(dirty,key=len,reverse=True):
            entries = folders[key]
            if not entries and key:
                del folders[key]
                folders[key[:-1]].pop(key[-1]+b'/',None)
                continue
            ordered = [entries[n] for n in sorted(entries)]
            orig = tree_id(prefix+h for prefix,h,_ in ordered)
            alt = tree_id(prefix+h for prefix,_,h in ordered)
            if orig in distinct:
                assert distinct[orig]==alt
            distinct[orig]=alt
            if key:
                folders[key[:-1]][key[-1]+b'/']=(b'40000 '+key[-1]+b'\0',orig,alt)
            else:
                assert orig.hex()==roots[rev]
                oldids.add(orig)
                revisions[alt.hex()]+=1
                results.append([rev,orig.hex(),alt.hex()])
    assert used==mapping.keys() and len(results)==len(steps)
    return results,dict(snapshots=len(results),changed_roots=sum(a!=b for _,a,b in results),
                        distinct_roots=len(oldids),distinct_proposals=len(revisions),
                        distinct_trees=len(distinct),changed_trees=sum(a!=b for a,b in distinct.items()),
                        changed_paths=len(actual),changed_path_versions=len(unique),
                        role_paths=Counter(role for _,role in renamed),tip=results[-1][2])


def run(private, inputs, files):
    work,steps,output,changes = history.prepare(private)
    assert inputs.parent==private and not files.is_relative_to(history.ROOT)
    assert changes==read(work/'collector.json')['changes']
    result,mapping,counts = bindings(private,work,inputs,output,files)
    bare = private/'recovered.git'
    git = history.recovery.git
    roots = dict(row.split() for row in git(bare,'log','--format=%H %T',history.PIN).decode().splitlines())
    assert len(roots)==len(steps)
    records,summary = rebuild(steps,mapping,roots)
    sizes = Counter(row.split()[1] for row in git(bare,'cat-file','--batch-check='+history.recovery.FMT,
                                                 '--batch-all-objects','--unordered').splitlines())
    assert sizes[b'tree']==summary['distinct_trees']
    assert summary['changed_roots']==len(records)
    assert len({k for k in output['active'] if output['active'][k] in mapping})==counts['tip_paths']
    write(result/'roots.json',records)
    report = dict(revision=history.PIN,program=digest(SELF),prior=read(files/'tree.json')['mapping'],
                  former=digest(inputs/'mapping.json'),changes=changes,roots=digest(result/'roots.json'),
                  mappings=digest(result/'mapping.json'),bindings=Counter(x['origin'] for x in mapping.values()),
                  tip_entries=len(output['active']),counts=counts,reconstruction=summary,
                  private_objects_written_to_git=False,commits_created=0,published=False)
    write(SELF.with_suffix('.json'),report)
    print(summary,flush=True)


if __name__=='__main__':
    if not __debug__ or len(sys.argv)!=4:
        raise SystemExit('Supply private work, ancestor results and previous reader trial directories')
    run(*(Path(v).resolve(strict=True) for v in sys.argv[1:]))
