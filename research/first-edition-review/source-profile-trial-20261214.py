"""Plan a private, path-preserving snapshot. Original commits and all references stay untouched."""
from collections import Counter,defaultdict
from hashlib import sha1, sha256
from importlib import import_module
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile
import argparse
import copy
import json
import os
import re
import subprocess
import tempfile

from part17_reader_zip import ROOT,HERE,digest,read,write
from source_tool_paths import portable_python,portable_node
import source_tool_paths

source = import_module('source-tree-inspection-20261214')
prior = import_module('profile-rehearsal-20261214')
scan = source.scan


def oid(data):
    return sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()


def archive(raw, paths, mask):
    assert all(len(p) == 1 for p in paths)
    with ZipFile(BytesIO(raw)) as old:
        assert len(set(old.namelist())) == len(old.namelist())
        files = {n:old.read(n) for n in old.namelist()}
        wanted = {p[0]:prior.hexd(files[p[0]]).decode() for p in paths}
        updated, mapping, counts = prior.rewrite(files,wanted,mask)
        data = BytesIO()
        with ZipFile(data,'w') as new:
            new.comment = old.comment
            for entry in old.infolist():
                new.writestr(copy.copy(entry),updated[entry.filename])
    with ZipFile(data) as result:
        assert result.namelist() == list(files)
        for name, original in files.items():
            after = result.read(name)
            if after != original:
                prior.compare(original,after,mask,mapping)
            assert not mask[0].search(after)
    return data.getvalue(),counts


def regular(name,raw,home,mask):
    roles, fragments = [],0
    if name.endswith('.py'):
        new, roles, fragments = portable_python(raw,home)
    elif name.endswith('.mjs'):
        new, roles, fragments = portable_node(raw,home)
        subprocess.run(['node','--input-type=module','--check'],input=new,check=True,capture_output=True)
    else:
        new,n = prior.replace_home(raw,mask)
        assert n > 0 and len(raw) == len(new)
        if name.endswith(('.json','.jsonl')):
            def parse(data):
                if name.endswith('.json'):
                    return json.loads(data)
                return [json.loads(s) for s in data.splitlines() if s.strip()]
            assert prior.shape(parse(raw)) == prior.shape(parse(new))
        elif name.endswith('.bin'):
            # Some worker stdout streams use .bin even though their contents are UTF-8.
            raw.decode('utf8')
            new.decode('utf8')
    assert new != raw and not mask[0].search(new)
    return new,roles,fragments


def load(work):
    receipt = read(work/'tree-summary.json')
    assert receipt['revision'] == source.PIN
    assert receipt['collector'] == digest(Path(source.__file__))
    for name,field in [('tree.raw','listing'),('sha256.txt','objects_sha256'),
                       ('locations.jsonl','positions_sha256'),('edges.jsonl','edges_sha256')]:
        assert digest(work/name) == receipt[field]
    listing = source.parse((work/'tree.raw').read_bytes())
    hashes = dict(line.split() for line in (work/'sha256.txt').read_text().splitlines())
    assert hashes.keys() == listing['blobs'].keys() and len(set(hashes.values())) == len(hashes)
    return listing,hashes


def graph(work, listing, hashes, changed, paths):
    # An edge is a literal full digest in a directly readable file. It may be a historical citation.
    reverse = {value:key for key,value in hashes.items()}
    consumers = defaultdict(set)
    with (work/'edges.jsonl').open(encoding='ascii') as stream:
        for line in stream:
            key, refs = json.loads(line)
            for ref in refs:
                if ref in reverse and reverse[ref] != key:
                    consumers[reverse[ref]].add(key)
    depths = [set(changed)]
    seen = set(changed)
    while True:
        more = {k for src in depths[-1] for k in consumers[src]} - seen
        if not more:
            break
        depths.append(more)
        seen.update(more)
    direct = {k for src in changed for k in consumers[src]}
    links = sorted((src,k) for src in changed for k in consumers[src])
    with (work/'impacted.jsonl').open('w',encoding='ascii') as f:
        for src,key in links:
            f.write(json.dumps([src,key])+'\n')
    def kinds(items):
        return dict(sorted(Counter(n.split('/')[0] if '/' in n else '(root)'
                                   for key in items for n in paths[key]).items()))
    return dict(link_pairs=len(links),direct_objects=len(direct),by_directory=kinds(direct),
                direct_also_changed=len(direct & set(changed)),
                further_levels=[len(s) for s in depths[1:]],affected_distinct=len(seen-set(changed)),
                all_consumers_by_directory=kinds(seen-set(changed)))


def draft(work, dest):
    listing, hashes = load(work)
    home = source.profile()
    mask = prior.masks(Path(home))
    paths = defaultdict(list)
    for name,key in listing['active'].items():
        paths[key].append(name)
    selected = defaultdict(set)
    with (work/'locations.jsonl').open(encoding='utf8') as f:
        for line in f:
            row = json.loads(line)
            if row['rule'] in {'local_profile','profile_binary'}:
                selected[row['object']].add(tuple(row['member']))
    sizes = listing['blobs']
    scanlist = dict(commits=[],blobs={k:sizes[k] for k in selected})
    stats, tools, containers, regions = Counter(),Counter(),Counter(),Counter()
    changes = {}
    blobs = dest/'blobs'
    blobs.mkdir()
    for key,kind,raw in scan.batch(work,scanlist):
        assert prior.hexd(raw).decode() == hashes[key]
        names = paths[key]
        if selected[key] == {()}:
            data,roles,nested = regular(names[0],raw,home,mask)
            stats['tool_paths'] += len(roles)
            stats['generator_fragments'] += nested
            tools.update(roles)
            stats['top_profile_occurrences'] += len(mask[0].findall(raw))
            stats['direct_files'] += len(names)
        else:
            assert all(n.endswith('.zip') for n in names)
            data,counts = archive(raw,selected[key],mask)
            containers.update(counts)
            stats['archives'] += len(names)
        assert not mask[0].search(data)
        regions.update(n.split('/')[0] if '/' in n else '(root)' for n in names)
        new = oid(data)
        file = blobs/new
        if file.exists():
            assert data == file.read_bytes()
        else:
            with file.open('xb') as out:
                out.write(data)
        changes[key] = dict(oid=new, sha256=prior.hexd(data).decode(), size=len(data))
    assert changes.keys() == selected.keys()
    stats['input_objects'] = len(changes)
    stats['new_objects'] = len({v['oid'] for v in changes.values()})
    stats['changed_paths'] = sum(regions.values())
    write(dest/'mapping.json',changes)
    report = dict(revision=source.PIN,script=digest(Path(__file__)),tools=digest(Path(source_tool_paths.__file__)),
                  review=digest(work/'tree-summary.json'),mapping=digest(dest/'mapping.json'),
                  paths=len(listing['active']),counts=stats,replacements=tools,archives=containers,
                  regions=regions,dependencies=graph(work,listing,hashes,changes,paths),
                  deployment=False,rewritten_history=False)
    write(dest/'plan.json',report)
    print('Profile plan',stats,containers,regions,flush=True)
    print('Direct references',report['dependencies'],flush=True)


def main():
    if not __debug__:
        raise RuntimeError('Assertions required')
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('work',type=Path)
    work = p.parse_args().work.resolve()
    assert not work.is_relative_to(ROOT)
    dest = Path(tempfile.mkdtemp(dir=work,prefix='variant-'))
    print('Variant',dest.name,flush=True)
    draft(work,dest)


if __name__ == '__main__':
    main()
