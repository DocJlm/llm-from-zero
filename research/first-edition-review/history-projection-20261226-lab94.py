"""Read-only comparison of the seven stored Lab94 runs in two pinned repositories."""
from collections import Counter
from hashlib import sha256
from importlib import import_module
from pathlib import Path, PurePosixPath
import json
import sys

from part17_reader_zip import ROOT, HERE, digest, read, write

links=import_module('history-projection-20261226-links')
trial=links.trial
BASE='labs/94-task-state/results/'
SELF=Path(__file__).resolve()
PIN=HERE/'history-projection-20261226.json'


def checksum(data):
    return sha256(data).hexdigest()


def files(repo,commit):
    contents=trial.git(repo,'ls-tree','-r','-z',commit,'--',BASE)
    paths={}
    for row in contents.split(b'\0')[:-1]:
        meta,raw=row.split(b'\t',1)
        mode,kind,key=meta.decode().split()
        name=raw.decode('utf8')
        assert kind=='blob' and mode=='100644' and name.startswith(BASE) and name not in paths
        paths[name]=key
    data={h:raw for h,kind,raw in links.groups(repo,set(paths.values()))}
    assert set(data)==set(paths.values())
    return paths,{name:data[h] for name,h in paths.items()}


def pair(raw):
    return len(raw),checksum(raw)


def run(folder,original,projected,versions,marked):
    top=folder+'report.json'
    report=json.loads(original[top])
    assert original[top]==projected[top]
    members={folder+x['path']:x for x in report['artifacts']}
    assert len(members)==len(report['artifacts'])
    assert members.keys()=={n for n in original if n.startswith(folder) and n!=top}
    counts=Counter()
    changes=[]
    edges={}

    def compare(name,source,kind,expected):
        assert name in members and pair(original[name])==expected
        new=pair(projected[name])
        if new==expected:
            assert projected[name]==original[name]
            counts['unchanged_'+kind]+=1
        else:
            entry=versions[expected[1]]
            assert name in entry['files'] and entry['copy']==new[1]
            counts['changed_'+kind]+=1
            assert (source,name) not in edges
            edges[source,name]=expected[1]
            changes.append(dict(record=source,field=kind,path=name,
                                original=list(expected),candidate=list(new)))
            assert new[1]!=expected[1]
        return new

    summary=[]
    for name,entry in sorted(members.items()):
        assert PurePosixPath(name).as_posix()==name and '..' not in PurePosixPath(name).parts
        size,h=compare(name,top,'artifact',(entry['bytes'],entry['sha256']))
        summary.append(dict(path=entry['path'],bytes=size,sha256=h))
    for name in sorted(members):
        if not name.endswith('.parent.json'):
            continue
        counts['sessions']+=1
        scenario=name.split('/workers/')[0]
        worker=json.loads(original[name])
        stem=scenario+'/workers/'+worker['session_id']
        assert stem+'.parent.json'==name
        for source in [name,scenario+'/parent.json',scenario+'/result.json']:
            for fileset in [original,projected]:
                row=json.loads(fileset[source])
                if source.endswith('/result.json'):
                    row=row['execution']
                if source!=name:
                    matches=[w for w in row['workers'] if w['session_id']==worker['session_id']]
                    assert len(matches)==1
                    row=matches[0]
                assert row==json.loads(fileset[name])
                for channel in ['stdout','stderr']:
                    assert all(row[channel+'_'+key]==worker[channel+'_'+key] for key in ('bytes','sha256'))
            for channel in ['stdout','stderr']:
                expected=(worker[channel+'_bytes'],worker[channel+'_sha256'])
                compare(stem+'.'+channel+'.bin',source,channel,expected)
    matched={(src,h) for (src,dest),h in edges.items()}
    assert len(matched)==len(edges)
    assert matched=={(n,h) for n in marked if n.startswith(folder) for h in marked[n]}
    assert counts['sessions']*6==sum(v for k,v in counts.items() if k.endswith(('stdout','stderr')))
    return dict(run=folder[len(BASE):-1],status=report['status'],scenarios=report['scenario_count'],
                top=checksum(original[top]),members=len(summary),counts=dict(counts),
                edges=len(edges),records=len({src for src,dest in edges})),summary,changes

def matches(raw,record):
    return pair(raw)==tuple(record)


def validate(proof,projected):
    listed={}
    for label,rows in proof['members'].items():
        for row in rows:
            name=BASE+label+'/'+row['path']
            assert name not in listed and matches(projected[name],(row['bytes'],row['sha256']))
            listed[name]=(row['bytes'],row['sha256'])
    assert set(listed)=={name for name in projected if name[len(BASE):].count('/')!=1 or not name.endswith('/report.json')}
    for item in proof['affected']:
        name=item['path']
        size,h=listed[name]
        assert matches(projected[name],item['candidate']) and tuple(item['candidate'])==listed[name]
        assert not matches(projected[name],item['original'])
        assert not matches(projected[name],(size+1,h))
        assert not matches(projected[name]+b'!',item['candidate'])
    return len(listed)


def examine(work):
    pin=read(PIN)
    repo=work/'candidate.git'
    for name,sha in pin['tools'].items():
        assert digest(HERE/name)==sha
    for key,name in [('version_table','reader-versions.json'),('references','citation-map.json')]:
        assert pin['links'][key]==digest(work/name)
    ref=read(work/'reader-versions.json')
    book=read(work/'citation-map.json')
    assert ref['source']==pin['source']==trial.PIN
    assert ref['tip']==pin['graph']['tip']==trial.git(repo,'rev-parse',trial.REF).decode().strip()
    old_keys,original=files(ROOT,ref['source'])
    new_keys,projected=files(repo,ref['tip'])
    assert old_keys.keys()==new_keys.keys() and len(original)==4167
    marked={n:book['original'][h] for n,h in new_keys.items() if h in book['original']}
    assert len(marked)==431 and sum(map(len,marked.values()))==1213
    assert not set(new_keys.values()) & (book['omitted'].keys()|book['copy'].keys())
    groups=sorted({n[len(BASE):].split('/')[0] for n in original})
    assert len(groups)==7
    proof=dict(source=ref['source'],tip=ref['tip'],members={},affected=[])
    checks=[]
    for group in groups:
        check,rows,changed=run(BASE+group+'/',original,projected,ref['items'],marked)
        proof['members'][group]=rows
        proof['affected'].extend(changed)
        checks.append(check)
    total=validate(proof,projected)
    changed={n for n in original if original[n]!=projected[n]}
    assert len(proof['affected'])==1213 and total==4160
    assert changed=={x['path'] for x in proof['affected']}
    proof_path=work/(SELF.stem+'.json')
    if not proof_path.exists():
        with proof_path.open('xb') as f:
            f.write((json.dumps(proof,sort_keys=True,ensure_ascii=False,indent=2)+'\n').encode('utf8'))
    reread=read(proof_path)
    assert reread==proof and validate(reread,projected)==total
    report=dict(program=digest(SELF),pin=digest(PIN),source=ref['source'],tip=ref['tip'],proof=digest(proof_path),
                runs=checks,paths=len(original),members=total,modified=len(changed),
                mapped_records=len(marked),mapped_edges=len(proof['affected']),
                totals=dict(sum((Counter(c['counts']) for c in checks),Counter())),
                negative_checks_per_edge=['original entry','wrong size','extra byte'],
                retested_execution=False,updated_historical_files=False,uploaded=False)
    write(SELF.with_suffix('.json'),report)
    print(report['modified'],report['totals'])


if __name__=='__main__':
    if not __debug__ or len(sys.argv)!=2:
        raise SystemExit('Use assertions and specify a local history projection directory')
    examine(Path(sys.argv[1]).resolve(strict=True))
