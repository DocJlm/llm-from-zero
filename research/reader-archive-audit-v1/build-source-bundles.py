"""Build the updated Lab157/158 source downloads from their fixed v1 bundles and check all member hashes."""
from hashlib import sha256
import json
from pathlib import Path
import posixpath
import re
from tempfile import TemporaryDirectory
import subprocess
import sys
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PUBLIC = ROOT/'docs/public/labs'
SOURCE = {
    '157-warehouse-route': ('warehouse', ['research/seed-rl-adoption-v1/data-audit.json']),
    '158-two-counter': ('two-counter', ['research/two-counter-core-v1/probability-replay.json',
                                       'research/two-counter-data-v1/data-audit-v2.json','research/reading/seed-oss-primary-v1.md',
                                       *('labs/158-two-counter/portable/'+name for name in
                                         ['two-counter-score-v2.zip','two-counter-neural-v1.zip','two-counter-queue-v1.zip'])]),
}


def encoded(value):
    return (json.dumps(value,ensure_ascii=False,indent=2)+'\n').encode()


def digest(blob):
    return sha256(blob).hexdigest()


def build(slug, prefix, extras):
    folder = PUBLIC/slug
    original = folder/(prefix+'-source-v1.zip')
    dest = folder/(prefix+'-source-v2.zip')
    with ZipFile(original) as z:
        assert z.testzip() is None
        blobs = {name:z.read(name) for name in z.namelist()}
    for name in extras:
        assert name not in blobs
        blobs[name] = (ROOT/name).read_bytes()
    if prefix=='warehouse':
        name = 'SOURCE-MANIFEST.json'
        manifest = json.loads(blobs.pop(name))
        manifest.update(format='warehouse-source-bundle-v2',files=[
            dict(path=k,bytes=len(v),sha256=digest(v)) for k,v in sorted(blobs.items())])
        blobs[name] = encoded(manifest)
    else:
        name = 'SHA256SUMS.json'
        blobs.pop(name)
        blobs[name] = encoded({k:digest(v) for k,v in sorted(blobs.items())})
    with ZipFile(dest,'w',compression=ZIP_DEFLATED) as z:
        for path,content in sorted(blobs.items()):
            member = ZipInfo(path,(2026,11,14,0,0,0))
            member.create_system=3
            member.external_attr=0o100644<<16
            z.writestr(member,content,compress_type=ZIP_DEFLATED)
    with ZipFile(dest) as z, TemporaryDirectory() as tmp:
        assert z.testzip() is None
        assert set(z.namelist())==set(blobs)
        z.extractall(tmp)
        root = Path(tmp)
        for path,blob in blobs.items():
            assert (root/path).read_bytes()==blob
        md_links = []
        for path,blob in blobs.items():
            if path.endswith('.md'):
                for link in re.findall(r'\[[^\]\n]+\]\(([^)\n ]+)\)',blob.decode('utf-8-sig')):
                    href = link.split('#')[0].split('?')[0]
                    if not href or ':' in href or href.startswith('/'):
                        continue
                    target = posixpath.normpath(posixpath.join(posixpath.dirname(path),href))
                    assert target in blobs,(path,href)
                    md_links.append(dict(member=path,href=href,target=target))
        lab = root/'labs'/slug
        if prefix=='warehouse':
            commands=[['test_routes.py'],['run_plan.py','--verify','plans/full-cpu-v1.json'],
                      ['route_cli.py','baseline','--inputs','data-v1/diagnostic/test/inputs.jsonl','--out','baseline-new']]
            responses = 'baseline-new/planner-responses.jsonl'
        else:
            commands=[['test_counter.py'],['counter_cli.py','reference','--inputs','data-v1/diagnostic/test/inputs.jsonl','--out','reference-new']]
            responses = 'reference-new/responses.jsonl'
        commands.append(['score_cli.py','--inputs','data-v1/diagnostic/test/inputs.jsonl','--responses',responses,'--out','score-new.json'])
        for args in commands:
            p=subprocess.run([sys.executable,'-B','-E','-s',*args],cwd=lab,capture_output=True)
            assert p.returncode==0,(args,p.stderr.decode('utf8',errors='replace'))
        score=json.loads((lab/'score-new.json').read_bytes())
        assert score['successes']==8
    if prefix=='warehouse':
        (folder/'source-manifest-v2.json').write_bytes(blobs[name])
        downloads=json.loads((folder/'download-manifest.json').read_bytes())
        for asset in downloads['assets']:
            old=Path(asset['path']).name
            replace={'source-manifest.json':'source-manifest-v2.json',original.name:dest.name}
            if old in replace:
                updated=folder/replace[old]
                asset['url']=asset['url'].replace(old,updated.name)
                asset.update(path=updated.relative_to(ROOT).as_posix(),bytes=updated.stat().st_size,sha256=digest(updated.read_bytes()))
        (folder/'download-manifest-v2.json').write_bytes(encoded(downloads))
    return dict(archive=dest.relative_to(ROOT).as_posix(),sha256=digest(dest.read_bytes()),members=len(blobs),added=extras,
                checked_links=md_links,commands=commands,analytical_reference_successes=score['successes'])


if __name__=='__main__':
    rows = [build(slug,prefix,extras) for slug,(prefix,extras) in SOURCE.items()]
    (HERE/'source-bundles.json').write_bytes(encoded(rows))
    print([(r['archive'],r['members'],len(r['checked_links'])) for r in rows])
