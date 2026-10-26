"""Cache bounded published proof assets and fixed-version trust implementation."""
from pathlib import Path
from urllib.request import build_opener, ProxyHandler, Request
from urllib.parse import quote
import hashlib, json, datetime, zipfile, io
R=Path(__file__).resolve().parents[2]; D=Path(__file__).resolve().parent
C=R/'.references/seed-prover-primary-v1'
opener=build_opener(ProxyHandler({'https':'http://127.0.0.1:7897'}))
rows=[]
groups=[('leanprover/lean4','ba2cbbf09d4978f416e0ebd1fceeebc2c4138c05','semantics/lean4',[
    'src/Init/Core.lean','src/Lean/Elab/Tactic/BuiltinTactic.lean',
    'src/Lean/Elab/Tactic/ElabTerm.lean','src/Lean/Meta/ReduceEval.lean',
    'src/Lean/Util/CollectAxioms.lean','tests/lean/run/decideNative.lean']),
    ('ByteDance-Seed/Seed-Prover','38c59cebaf969ac259196eb091757518d5b54c67','repo',[
    'SeedProver-1.5/Putnam2025.zip','SeedProver-1.5/SeedProver-1.5.pdf'])]
for repo,commit,prefix,wanted in groups:
    tree=json.loads((C/prefix/'tree.json').read_bytes())
    blobs={x['path']:x for x in tree['tree'] if x['type']=='blob'}
    for name in wanted:
        assert name in blobs,name
        url=f'https://raw.githubusercontent.com/{repo}/{commit}/'+quote(name,safe='/')
        with opener.open(Request(url,headers={'User-Agent':'llm-from-zero-source-audit'}),timeout=55) as response:
            raw=response.read()
        assert hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==blobs[name]['sha']
        target=C/prefix/name;target.parent.mkdir(parents=True,exist_ok=True)
        with target.open('xb') as f:f.write(raw)
        record={'path':target.relative_to(R).as_posix(),'url':url,'bytes':len(raw),
                'sha256':hashlib.sha256(raw).hexdigest(),'git_blob_sha1':blobs[name]['sha'],
                'reading_state_at_acquisition':'unread'}
        rows.append(record);print(name,len(raw),flush=True)
        with (D/'followups-progress.jsonl').open('a',encoding='utf-8',newline='\n') as f:
            f.write(json.dumps(record,ensure_ascii=False)+'\n')
        if name.endswith('.zip'):
            with zipfile.ZipFile(io.BytesIO(raw)) as archive:
                inventory=[{'name':x.filename,'bytes':x.file_size,'compressed_bytes':x.compress_size,
                            'sha256':hashlib.sha256(archive.read(x)).hexdigest()}
                           for x in archive.infolist() if not x.is_dir()]
            (D/'published-proof-inventory.json').write_text(json.dumps({
                'archive':record,'members':inventory,'all_members_read':False,
                'all_members_compiled':False},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
with (D/'followups-acquisition.json').open('x',encoding='utf-8',newline='\n') as f:
    json.dump({'retrieved_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),
               'files':rows,'new_read_credit':0},f,ensure_ascii=False,indent=2);f.write('\n')
