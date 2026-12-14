"""Bind current reader checks to the scratch variant, retaining the original comparison identities."""
from collections import Counter
from importlib import import_module
from pathlib import Path
from tempfile import mkdtemp
from zipfile import ZipFile
import json
import os
import subprocess
import sys

from part17_reader_zip import ROOT,HERE,digest,read,write

trial = import_module('source-profile-trial-20261214')
git_tools = import_module('tree-objects-20261214')
scan = trial.scan
PIN = trial.source.PIN
UPDATE = 'a732e0ca889cc1098d417a6b0137265741e7550b'
R = 'research/first-edition-review/'
INDEX = R+'reader-revision-index-20261214.json'
PUBLIC = 'docs/public/'
PLAN = 'scripts/pages-downloads.json'
WAREHOUSE = PUBLIC+'labs/157-warehouse-route/'
SOURCES = {'visual-sequence-examples.json':'labs/98-visual-sequence/results/reference-v1/report.json',
           'flow-examples.json':'labs/111-flow-matching/results/reader-interface-v1/report.json'}


def encode(value):
    return (json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n').encode()


def git_data(rev,name):
    return scan.inv.git('show',rev+':'+name)


def main(dest, sample):
    assert sample.parent == dest and sample.name.startswith('reader-') and not dest.is_relative_to(ROOT)
    assert read(dest/'tree.json')['temporary_tree'] == read(dest/'sample.json')['tree']
    original,hashes = trial.load(dest.parent)
    assert digest(dest/'mapping.json') == read(dest/'plan.json')['mapping']
    mapping = read(dest/'mapping.json')
    updated = {n for n in scan.inv.git('diff','--name-only',PIN,UPDATE).decode().splitlines()}
    assert updated == {'HANDOFF.md','README.md','research/first-edition-remaining-20261021.md',
                       R+'README.md',R+'video-originals-20261214.json',R+'video-originals-20261214.md',
                       'scripts/verify-video-export.mjs','tests/video-time.test.mjs'}
    sandbox = Path(mkdtemp(dir=dest,prefix='bindings-'))
    queue, notes = {}, {}
    candidates = {}
    for key,item in mapping.items():
        f = dest/'blobs'/item['oid']
        assert digest(f)==item['sha256']
        candidates[key]=f
    mask = trial.prior.masks(Path(trial.source.profile()))
    def put(name,raw,reason):
        assert not mask[0].search(raw)
        original_bytes = git_data(UPDATE,name)
        assert name not in queue and raw != original_bytes
        queue[name] = raw
        notes[name] = dict(reason=reason, original=trial.sha256(original_bytes).hexdigest(),
                           candidate=trial.sha256(raw).hexdigest(), size=len(raw))
    def altered(name):
        return candidates[original['active'][name]].read_bytes()
    def record(item,data):
        item.update(bytes=len(data),sha256=trial.sha256(data).hexdigest())
    def change(name):
        ident = original['active'][name]
        return hashes[ident],mapping[ident]['sha256']
    # Only metadata whose stated purpose is to identify the currently readable bytes.
    for filename,source in SOURCES.items():
        key = 'docs/.vitepress/theme/data/'+filename
        value = json.loads(git_data(UPDATE,key))
        row, = [x for x in (value['sources'] if 'sources' in value else [value['report']]) if x['path']==source]
        old,new = change(source)
        assert row['sha256'] == old and row['bytes']==len(altered(source))
        raw = git_data(UPDATE,key)
        assert raw.count(old.encode()) == 1
        row['sha256'] = new
        replaced = raw.replace(old.encode(),new.encode())
        assert json.loads(replaced)==value
        put(key,replaced,'live_web_source')
    routes = json.loads(git_data(UPDATE,PLAN))
    history = {PUBLIC+row['path']:row for row in routes['history']}
    prior = sorted(k for k in history if original['active'][k] in mapping)
    assert len(prior)==4 and not any(original['active'][PUBLIC+r['path']] in mapping for r in routes['release'])
    for key in prior:
        assert history[key]['sha256']==change(key)[0]
        record(history[key],altered(key))
    put(PLAN,encode(routes),'history_archive_identity')
    for folder in ('121-small-lm-project','122-capability-project'):
        name = PUBLIC+'labs/'+folder+'/SHA256SUMS.txt'
        raw = git_data(UPDATE,name)
        for key in prior:
            if Path(name).parent == Path(key).parent:
                old,new = change(key)
                suffix = '  '+Path(key).name
                assert raw.count((old+suffix).encode())==1
                raw = raw.replace((old+suffix).encode(),(new+suffix).encode())
        put(name,raw,'local_table')
    archive = WAREHOUSE+'warehouse-source-v1.zip'
    manifest = WAREHOUSE+'source-manifest.json'
    with ZipFile(candidates[original['active'][archive]]) as z:
        raw = z.read('SOURCE-MANIFEST.json')
        for row in json.loads(raw)['files']:
            data = z.read(row['path'])
            assert len(data)==row['bytes'] and trial.sha256(data).hexdigest()==row['sha256']
    put(manifest,raw,'warehouse_member_identity')
    name = WAREHOUSE+'download-manifest.json'
    data = json.loads(git_data(UPDATE,name))
    changed = []
    for row in data['assets']:
        target = row['path']
        if target in (archive,manifest):
            assert row['sha256']==hashes[original['active'][target]]
            record(row,raw if target==manifest else altered(archive))
            changed.append(target)
    assert set(changed)=={archive,manifest}
    put(name,encode(data),'warehouse_download_identity')
    index = json.loads(git_data(UPDATE,INDEX))
    old = {}
    for name,row in index['files'].items():
        if name in queue:
            assert row['reader']==notes[name]['original']
            old[name] = dict(row)
            row.update(reader=notes[name]['candidate'],bytes=notes[name]['size'])
    assert set(old)=={PLAN,PUBLIC+'labs/121-small-lm-project/SHA256SUMS.txt'}
    index['private_trial'] = dict(original_revision=UPDATE,pre_projection=old)
    put(INDEX,encode(index),'live_index_with_original_rows')

    system = git_tools.Sandbox(sandbox)
    full = system.read_tree(UPDATE)
    system.git('read-tree','--no-sparse-checkout',UPDATE)
    assert system.git('write-tree').decode().strip()==system.git('rev-parse',UPDATE+'^{tree}').decode().strip()
    objects,edits = {},{}
    for name,key in original['active'].items():
        if name in updated:
            continue
        mode,h = full[name.encode()]
        assert h == key
        if key in mapping:
            edited = mapping[key]['oid']
            objects[edited] = candidates[key]
            edits[name.encode()] = (mode,edited)
    for name in sorted(updated):
        raw = git_data(UPDATE,name)
        if mask[0].search(raw):
            assert name == 'HANDOFF.md'
            put(name,trial.prior.replace_home(raw,mask)[0],'changed_handoff')
    for name,raw in queue.items():
        mode,h = full[name.encode()]
        assert name.encode() not in edits
        key = trial.oid(raw)
        target = sandbox/key
        with target.open('xb') as f:
            f.write(raw)
        edits[name.encode()] = (mode,key)
        objects[key]=target
    keys=sorted(objects)
    stdin=''.join(objects[k].as_posix()+'\n' for k in keys).encode('utf8')
    ids=system.git('hash-object','--no-filters','-w','--stdin-paths',raw=stdin)
    assert ids.decode().splitlines()==keys
    system.git('update-index','-z','--index-info',raw=git_tools.encode(edits))
    tree = system.git('write-tree').decode().strip()
    variant = system.read_tree(tree)
    assert full.keys()==variant.keys() and full | edits == variant
    # The sampled test inputs are real files. The dependency junction is never a write destination.
    newfiles = {n:git_data(UPDATE,n) for n in updated}
    newfiles.update(queue)
    for path in SOURCES.values():
        newfiles[path]=altered(path)
    for name,data in newfiles.items():
        sample_file = (sample/name).resolve()
        assert sample_file.is_relative_to(sample) and trial.oid(data)==variant[name.encode()][1]
        if sample_file.exists():
            assert trial.oid(sample_file.read_bytes()) in {full[name.encode()][1],original['active'].get(name),
                mapping.get(original['active'].get(name),{}).get('oid'),variant[name.encode()][1]}
        sample_file.parent.mkdir(parents=True,exist_ok=True)
        if not sample_file.exists() or data!=sample_file.read_bytes():
            sample_file.write_bytes(data)
    checked={}
    for folder,dirs,files in os.walk(sample,followlinks=False):
        if Path(folder)==sample:
            dirs[:]=[d for d in dirs if d!='node_modules']
        for filename in files:
            f=Path(folder)/filename
            key = f.relative_to(sample).as_posix().encode()
            assert f.resolve().is_relative_to(sample)
            assert trial.oid(f.read_bytes())==variant[key][1]
            checked[key]=variant[key]
    assert not (sample/'.references').exists()
    report = dict(revision=UPDATE,prior=PIN,script=digest(Path(__file__)),tree=tree,
                  source_tree=system.git('rev-parse',UPDATE+'^{tree}').decode().strip(),
                  entries=len(full),changed=len(edits),object_hash=trial.sha256(git_tools.encode(variant)).hexdigest(),
                  sample=len(checked),sample_hash=trial.sha256(git_tools.encode(checked)).hexdigest(),
                  rebound=notes,original_revision_entries=len(old),history_archives=len(prior),
                  live_reader_metadata_only=True,git_refs_changed=False,public=False)
    write(dest/'bound.json',report)
    print('Verified',len(full),'paths,',len(edits),'changes,',len(checked),'test inputs, tree',tree,flush=True)


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    main(*(Path(arg).resolve(strict=True) for arg in sys.argv[1:]))
