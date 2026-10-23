from pathlib import Path
import json,hashlib
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/140-sparse-blocks';B=D/'before-package-v2';assert not B.exists();B.mkdir()
for p in [L/'worlds.py',L/'README.md',D/'package.json',R/'research/sparse-block-lab-acceptance-v1.json',D/'package.py',D/'run-external.py']:
    (B/p.name).write_bytes(p.read_bytes())
for name in ['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md']:
    q=B/'maintenance'/name;q.parent.mkdir(parents=True,exist_ok=True);q.write_bytes((R/name).read_bytes())
E=D/'external-v1';E.mkdir()
for p in D.glob('external-*'):
    if p.is_file():(E/p.name).write_bytes(p.read_bytes())
(D/'index-whitespace-v1.log').write_bytes((D/'index-whitespace.log').read_bytes())
p=L/'worlds.py';old=p.read_bytes();new=old.rstrip(b'\r\n')+b'\n';assert old!=new and old.rstrip()==new.rstrip();p.write_bytes(new)
p=L/'README.md';p.write_text(p.read_text(encoding='utf8').replace('model-check-v2','model-check-v3'),encoding='utf8')
p=D/'package.py';s=p.read_text(encoding='utf8').replace('model-check-v2','model-check-v3').replace('lab140-sparse-blocks-v1.zip','lab140-sparse-blocks-v2.zip');p.write_text(s,encoding='utf8')
p=D/'run-external.py';s=p.read_text(encoding='utf8').replace('lab140-sparse-blocks-v1.zip','lab140-sparse-blocks-v2.zip').replace('lab140-external-run/','lab140-external-run-v2/').replace("'model-check-v2':'rerun-model'","'model-check-v3':'rerun-model'");p.write_text(s,encoding='utf8')
(D/'package-v2-reason.json').write_text(json.dumps({'reason':'Staged whitespace check rejected an extra blank line atEOF;currentworlds fixed,bytepreserved v1source retained','old_worlds_sha256':hashlib.sha256(old).hexdigest(),'new_worlds_sha256':hashlib.sha256(new).hexdigest(),'equal_after_trailing_whitespace_normalization':True,'v1_archive_and_execution_records_retained':True},indent=2)+'\n',encoding='utf8')
