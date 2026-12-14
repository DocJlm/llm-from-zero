"""Audit reader files by their actual contents. Do not unpack, import or execute archive contents."""
from collections import Counter
from importlib import import_module
from pathlib import Path
from zipfile import ZipFile
import sys

from part17_reader_zip import ROOT,HERE,digest,read,write

b = import_module('reader-paths-20261214')
scan = import_module('publication-content-20261214')
PUBLIC = ROOT/'docs/public'


def verify():
    report = read(HERE/'reader-paths-20261214.json')
    updates = read(HERE/'reader-revision-index-20261214.json')
    assert report['script'] == digest(Path(b.__file__))
    for name,item in updates['files'].items():
        assert digest(ROOT/name) == item['reader'] and (ROOT/name).stat().st_size == item['bytes']
    plan = read(ROOT/b.PLAN)
    history = {r['path']:r for r in plan['history']}
    routed = {r['path']:r for r in plan['release']}
    assert len(routed) == 29 and len(history) == 20
    chart = {p:h for h,p in (line.split('  ') for line in (ROOT/b.CHECKS).read_text(encoding='utf8').splitlines())}
    assert len(chart) == 198 and history.keys().isdisjoint(chart) and routed.keys() < chart.keys()
    paths = {file.relative_to(PUBLIC).as_posix() for file in PUBLIC.rglob('*.zip')}
    assert paths == history.keys() | chart.keys()
    for name,row in (routed|history).items():
        assert row['bytes'] == (PUBLIC/name).stat().st_size
        if name in chart:
            assert row['sha256'] == chart[name]
        else:
            assert digest(PUBLIC/name) == row['sha256']
    stats = Counter()
    mask,_ = b.find_user()
    def visit(group, name, data, depth):
        stats[group+('_members' if depth else '_files')] += 1
        if depth == 0:
            stats[group+'_bytes'] += len(data)
        fmt = scan.archive_type([name], data)
        if fmt:
            assert depth < 7
            stats['containers'] += 1
            for child,n,raw in scan.entries(fmt,data):
                assert len(raw) == n
                visit(group,child,raw,depth+1)
        else:
            # Include binary members in the byte search. Do not interpret their data.
            if b'users' in data.lower():
                assert not mask.search(data)
            if data.startswith((b'\xff\xfe',b'\xfe\xff')):
                try:
                    value = data.decode('utf16')
                except UnicodeError:
                    stats['unsupported_bom'] += 1
                else:
                    assert not mask.search(value.encode('utf8'))
    for f in sorted(PUBLIC.rglob('*')):
        if not f.is_file():
            continue
        name = f.relative_to(PUBLIC).as_posix()
        if name in history:
            continue
        data = f.read_bytes()
        if name in chart:
            assert b.sha(data) == chart[name]
        visit('attachment' if name in routed else 'site',name,data,0)
    print('Active inputs',stats,flush=True)
    assert stats['attachment_files'] == 29 and stats['site_members']+stats['attachment_members'] == 129992
    local = Counter()
    for p in (PUBLIC/'labs').rglob('SHA256SUMS*.txt'):
        local['tables'] += 1
        keys = set()
        for line in p.read_text(encoding='utf8').splitlines():
            h,rel = line.split('  ')
            path = (p.parent/rel).resolve()
            assert path.is_relative_to(PUBLIC) and path not in keys and digest(path) == h
            keys.add(path)
            local['rows'] += 1
    assert local == {'tables':62,'rows':2597}
    subset = {}
    project = read(ROOT/'labs/124-research-reporting/project-walk/sources.json')['archives']
    old = read(ROOT/'labs/121-small-lm-project/results/ddp-cpu-v2/stage.json')
    project['small-lm-project-v3'] = dict(path='labs/121-small-lm-project/small-lm-project-v3.zip',
        sha256=old['v3'],members={'labs/121-small-lm-project/'+k:v for k,v in old['from_v3'].items()})
    for key,entry in project.items():
        name = entry['path']
        if name == b.LAB122:
            assert entry['sha256'] == b.lab.LEGACY
        elif name in report['archives']:
            assert entry['sha256'] == report['archives'][name]['original']
        else:
            assert chart[name] == entry['sha256']
        with ZipFile(PUBLIC/name) as z:
            for member,h in entry['members'].items():
                assert b.sha(z.read(member)) == h
        subset[key] = len(entry['members'])
    assert sum(subset.values()) == 71
    return dict(script=digest(Path(__file__)),packages=digest(HERE/'reader-paths-20261214.json'),
                revision_index=digest(HERE/'reader-revision-index-20261214.json'),
                checksums=digest(ROOT/b.CHECKS),plan=digest(ROOT/b.PLAN),notices=digest(PUBLIC/'notices/experiment-packages.txt'),
                local=local,checked=stats,historical_zip_paths_excluded_from_path_check=len(history),
                previous_profile_spelling_hits=0,companion_member_hashes=subset,uploaded=False)


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    result = verify()
    write(Path(__file__).with_suffix('.json'),result)
    print(result['local'],result['companion_member_hashes'])
