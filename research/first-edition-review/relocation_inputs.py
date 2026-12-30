from collections import Counter
from hashlib import sha256
from io import BytesIO
from pathlib import Path, PurePosixPath, PureWindowsPath
from zipfile import ZipFile
import json
import re

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
PUBLIC=ROOT/'docs/public'
SOURCE=HERE/'edition-rebuild-20261226.json'
PREVIOUS=json.loads(SOURCE.read_bytes())['literals']['review']
CHART=PUBLIC/'labs/archive-checksums.txt'
DIGEST={p:h for h,p in (r.split('  ',1) for r in CHART.read_text('utf8').splitlines())}
EXTERNAL={'release/'+Path(row['path']).name:row['path'] for row in
          json.loads((ROOT/'scripts/pages-downloads.json').read_bytes())['release']}
# Keep the old 200-path check meaningful after adding the GLM-V handout.
# Verify the exact prior table, then the new row against its own build record.
HANDOUT='labs/130-glmv-curriculum-sampling/glmv-curriculum-sampling-v3.zip'
handout=json.loads((HERE/'glmv-handout-20261228.json').read_bytes())
assert len(EXTERNAL)==29 and len(DIGEST)==201
assert set(EXTERNAL.values())<=DIGEST.keys() and HANDOUT not in EXTERNAL.values()
assert DIGEST[HANDOUT]==handout['current']
extra=handout['current']+'  '+HANDOUT+'\n'
text=CHART.read_text('utf8')
assert text.count(extra)==1
# A new same-name Lab106 ZIP keeps the trial records and omits the voice files.
# Verify both intermediate tables without changing the active download identities.
voice=json.loads((ROOT/'docs/.vitepress/voice-version.json').read_bytes())
assert voice['path']=='labs/speech-generation/speech-generation.zip'
assert DIGEST[voice['path']]==voice['current'] and voice['current']!=voice['previous']
# Reconstruct only the earlier checksum table. Keep DIGEST on the live ZIPs.
supplements=json.loads((ROOT/'docs/.vitepress/notice-versions.json').read_bytes())
assert len(supplements)==4
# Undo the two browser-notice editions for older checks only. Keep DIGEST current.
assert sha256(text.encode()).hexdigest()=='638e701d9f0a043e747e27e0523e6d7ce71dd8120a9969df3383c2dc1e3fe4c8'
app_index=(ROOT/'docs/.vitepress/application-versions.json').read_bytes()
assert sha256(app_index).hexdigest()=='ee63693a2e7105e461cc02e53d5cd91f716ef0b12f6620427a6831ff60355c0f'
browser_rows=[r for r in json.loads(app_index) if 'browserMember' in r]
assert len(browser_rows)==2
for row in browser_rows:
    assert DIGEST[row['path']]==row['current'] and row['path'] not in EXTERNAL.values()
    exact=row['current']+'  '+row['path']+'\n'
    assert text.count(exact)==1
    text=text.replace(exact,row['previous']+'  '+row['path']+'\n')
# Reverse only the three recorded ZIP substitutions when checking older manifests.
# The active lookups keep the current masked downloads.
assert sha256(text.encode()).hexdigest()=='e9365b06ce60aff850d2154b3aaa0d2a9e1d5802f9f8479f776e53c6ff322a74'
archive_proof=(HERE/'reader-packages-20261229.json').read_bytes()
assert sha256(archive_proof).hexdigest()=='7677d66f61caefe9356e493fcc8493a8e7bf6c48ef0bba02dbcbd0e30893c9ef'
archive_updates=json.loads(archive_proof)['archives']
assert len(archive_updates)==3
for path,row in archive_updates.items():
    assert DIGEST[path]==row['after'] and row['before']!=row['after']
    latest=row['after']+'  '+path+'\n'
    assert text.count(latest)==1
    text=text.replace(latest,row['before']+'  '+path+'\n')
# The Part V download acquired a NumPy verification script. Undo just
# this substitution for the previous table checks, never for DIGEST.
TEXT_ZIP='labs/text-language/text-language.zip'
TEXT_NOW='a937e5687c0908df0d6cbfa5a5c2b4bb8b73f0ff0b91a4690c1972e12ff43554'
TEXT_BEFORE='1c3e3221d0b297a04d1c3455e866dafb89f5b0b035af3616e8dca75a58859a70'
assert sha256(text.encode()).hexdigest()=='1f7fe16f19582068f08c07c9802389e566a90c4d86601117555653236a87f68c'
assert DIGEST[TEXT_ZIP]==TEXT_NOW and TEXT_ZIP not in EXTERNAL.values()
entry=TEXT_NOW+'  '+TEXT_ZIP+'\n'
assert text.count(entry)==1
text=text.replace(entry,TEXT_BEFORE+'  '+TEXT_ZIP+'\n')
assert sha256(text.encode()).hexdigest()=='1465bb758e7a20176d96423f5dc174676d092d313a0253c2e444a1f3caba2105'
for item in supplements:
    assert DIGEST[item['path']]==item['current']
    line=item['current']+'  '+item['path']+'\n'
    assert text.count(line)==1
    text=text.replace(line,item['previous']+'  '+item['path']+'\n')
assert sha256(text.encode()).hexdigest()=='ebfa5a99fbb43f82ce90de108bf1ee6239f159179e227938fbf198c71b092a43'
prior=text.replace(voice['current']+'  '+voice['path'],voice['previous']+'  '+voice['path'])
assert sha256(prior.encode()).hexdigest()=='985cab51847b7cc403c607245988690e2cad2f6cdf1ad83108cafa294b72399f'
assert sha256(prior.replace(extra,'').encode()).hexdigest()=='dbd6f367fc1004675ef4151e95ad40a10fffc93191ccc76f5399cac057db812e'


def former_root():
    # The historical prefix is part of a published run record, not an instruction to use this path.
    record=json.loads((PUBLIC/'labs/149-index-reuse/isolation-v1/train-spec.json').read_bytes())
    p=PureWindowsPath(record['data'])
    assert p.is_absolute() and p.parts[-3:]==('labs','149-index-reuse','data-v1')
    assert len(p.parts)>=5 and len(p.parents[2].parts)>1
    return p.parents[2]


OLD=former_root()


def path_of(k):
    v=EXTERNAL[k] if k.startswith('release/') else k.removeprefix('pages/')
    assert not PurePosixPath(v).is_absolute() and '..' not in PurePosixPath(v).parts
    return v


def read_blob(k):
    p=path_of(k)
    raw=(PUBLIC/p).read_bytes()
    if p.endswith('.zip'):
        assert sha256(raw).hexdigest()==DIGEST[p]
    return raw


def spellings(path,escaped=False):
    prefix=path.as_posix()
    variants={prefix,prefix.replace('/','\\'),prefix.replace('/','\\\\')}
    if escaped:
        return {json.dumps(v,ensure_ascii=True)[1:-1].encode().lower() for v in variants}
    return {v.encode(enc).lower() for v in variants for enc in ('utf8','utf-16le','utf-16be')}


DIRECT=spellings(OLD)
ESCAPED=spellings(OLD,True)


def match(raw):
    data=raw.lower()
    if any(p in data for p in DIRECT):return 'literal'
    if any(p in data for p in ESCAPED):return 'escaped'
    return None


def nested(raw):
    return raw.startswith((b'PK\x03\x04',b'PK\x05\x06'))


def fields(x,key='(root)'):
    if isinstance(x,dict):
        for k,v in x.items():
            yield from fields(k,'(key)')
            yield from fields(v,k)
    elif isinstance(x,list):
        for v in x:
            yield from fields(v,key)
    elif isinstance(x,str):
        prefix=OLD.as_posix().lower()
        norm=x.lower().replace('\\','/')
        if prefix in norm:
            yield (key if re.fullmatch('[a-zA-Z0-9_-]{1,62}',key) else '(dynamic)'),norm


def checksum(p):
    h=sha256()
    with p.open('rb') as f:
        for block in iter(lambda:f.read(1024*1024),b''):h.update(block)
    return h.hexdigest()


def save(file,obj):
    data=(json.dumps(obj,ensure_ascii=False,indent=2)+'\n').encode()
    if file.exists():
        assert file.read_bytes()==data,file.name
    else:
        with file.open('xb') as f:f.write(data)
