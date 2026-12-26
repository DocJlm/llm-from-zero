"""Replay every path change on a linear history without writing Git objects or refs."""
from collections import Counter, defaultdict
from importlib import import_module
from pathlib import Path
import json
import sys

from part17_reader_zip import digest, read, write

scan = import_module('history-presence-20261226')
SELF = Path(__file__).resolve()
GROUPS = ['profile','former_query_file','speech-main','speech-correction','audio','any_reviewed','invalid_zip']


def record(series):
    counts = [n for _,n in series]
    present = [rev for rev,n in series if n]
    spans = sum(bool(n) and (j==0 or not counts[j-1]) for j,n in enumerate(counts))
    return dict(snapshots=len(present),spans=spans,
                first=present[0] if present else None,last=present[-1] if present else None,
                peak_paths=max(counts),tip_paths=counts[-1])


def replay(steps, tagged):
    alive, touched = {}, set()
    series = {name:[] for name in GROUPS}
    amounts = Counter()
    union = defaultdict(set)
    versions = defaultdict(set)
    for oid,edits in steps:
        for name,_,old,_,new in edits:
            if old in tagged:
                assert alive.pop(name)==old
                amounts.subtract(tagged[old])
            assert name not in alive
            if new in tagged:
                alive[name]=new
                touched.add(new)
                amounts.update(tagged[new])
                for key in tagged[new]:
                    union[key].add(name)
                    versions[key].add((name,new))
        for key in series:
            assert amounts[key]>=0
            series[key].append((oid,amounts[key]))
    assert touched==set(tagged)
    summary = {}
    for key in GROUPS:
        ids = {h for h,keys in tagged.items() if key in keys}
        active = {n:h for n,h in alive.items() if h in ids}
        kept = set(active.values())
        assert len(active)==series[key][-1][1]
        summary[key] = dict(**record(series[key]),objects=len(ids),tip_objects=len(kept),
                            ancestor_only_objects=len(ids-kept),union_paths=len(union[key]),
                            path_versions=len(versions[key]),ancestor_only_paths=len(union[key]-active.keys()),
                            obsolete_versions_on_tip_paths=sum(n in active and active[n]!=h for n,h in versions[key]))
    return alive,summary,series


def regress():
    # Two clips may live inside one archive. A past-only version can have a path still in use.
    labels = {'x':{'audio','speech-main','speech-correction','any_reviewed'},
              'y':{'profile','any_reviewed'}}
    change = lambda n,a,b: (n,None,a,None,b)
    seq = [('a',[change('pack','-', 'x'),change('log','-','y')]),
           ('b',[change('pack','x','-'),change('log','y','-')]),
           ('c',[change('log','-','x'),change('copy','-','x')])]
    live,groups,_ = replay(seq,labels)
    assert live=={'log':'x','copy':'x'}
    assert groups['audio']['tip_paths']==2 and groups['audio']['tip_objects']==1
    assert groups['audio']['spans']==2 and groups['audio']['snapshots']==2
    assert groups['any_reviewed']['obsolete_versions_on_tip_paths']==1
    assert groups['profile']['ancestor_only_objects']==1 and not groups['profile']['tip_paths']
    assert groups['former_query_file']['first'] is None
    try:
        replay(seq+[('d',[change('log','y','x')])],labels)
    except AssertionError:
        return
    raise AssertionError('Accepted inconsistent old object')


def run(private):
    regress()
    work,steps,listing,change_hash = scan.prepare(private)
    verification = read(Path(scan.recovery.__file__).with_suffix('.json'))
    source = verification['matching_inventories']
    assert verification['revision']==scan.PIN and verification['strict_fsck_silent']
    assert verification['program']==digest(Path(scan.recovery.__file__))
    assert source['types']['blob']==len(listing['blobs'])
    assert source['content_bytes']['blob']==sum(listing['blobs'].values())
    assert source['tip_paths']==len(listing['active']) and source['commits']==len(steps)
    outside = private/'changes.raw'
    if outside.exists():
        assert scan.recovery.checksum(outside)==change_hash
    info = read(work/'collector.json')
    assert info['revision']==scan.PIN and info['changes']==change_hash
    assert info['findings_sha256']==digest(work/'positions.jsonl')
    assert info['code']==digest(Path(scan.__file__)) and info['reader']==digest(Path(scan.scan.__file__))
    tagged = defaultdict(set)
    counts = defaultdict(Counter)
    encodings = Counter()
    for line in (work/'positions.jsonl').read_bytes().splitlines():
        obj = json.loads(line)
        h, label = obj['oid'], obj['group']
        assert h in listing['blobs']  # do not mix commit matches with file matches
        if label=='profile_name':
            label='profile'
        assert label in GROUPS
        counts[label]['member' if obj['member'] else 'outer']+=1
        encodings.update(obj.get('encodings',[]))
        tagged[h].add(label)
        if label.startswith('speech-'):
            tagged[h].add('audio')
        if label!='invalid_zip':
            tagged[h].add('any_reviewed')
    alive,groups,series = replay(steps,tagged)
    assert alive=={n:h for n,h in listing['active'].items() if h in tagged}
    assert groups['former_query_file']['objects']==6 and not groups['former_query_file']['tip_paths']
    assert groups['audio']['tip_paths']==11
    assert groups['any_reviewed']['tip_paths']<=groups['audio']['tip_paths']+groups['profile']['tip_paths']
    assert len(series['profile'])==1735
    write(work/'snapshots.json',series)
    report = dict(revision=scan.PIN,recovery=digest(Path(scan.recovery.__file__).with_suffix('.json')),
                  collector=info,program=digest(SELF),locations=counts,encodings=encodings,groups=groups,
                  snapshots_sha256=digest(work/'snapshots.json'),published=False,refs_changed=False)
    write(SELF.with_suffix('.json'),report)
    for key,item in groups.items():
        print(key,'snapshots',item['snapshots'],'tip paths',item['tip_paths'],'past-only objects',item['ancestor_only_objects'])


if __name__=='__main__':
    if not __debug__ or len(sys.argv)!=2:
        raise SystemExit('Run with assertions enabled and a private directory argument')
    run(Path(sys.argv[1]).resolve(strict=True))
