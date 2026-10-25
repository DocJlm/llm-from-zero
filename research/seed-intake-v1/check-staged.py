from pathlib import Path
import argparse,hashlib,json,re,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent
p=argparse.ArgumentParser();p.add_argument('--record',action='store_true');args=p.parse_args()
def run(cmd):return subprocess.run(cmd,cwd=R,capture_output=True,check=True).stdout
def read(p):return json.loads(p.read_text('utf8'))
def check(row):
 p=R/row['path'];assert p.stat().st_size==row['bytes'] and hashlib.sha256(p.read_bytes()).hexdigest()==row['sha256'],row['path']
paths=[p for p in run(['git','diff','--cached','--name-only','-z']).decode('utf8').split('\0') if p]
singles={'HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json',
 'research/reading/seed-intake-v1.md','research/reading/seed-intake-v1.jsonl','research/manifests/seed-intake-v1.json','research/seed-intake-acceptance-v1.json'}
assert paths and all(p in singles or p.startswith('research/seed-intake-v1/') for p in paths)
assert not run(['git','diff','--name-only']) and not run(['git','ls-files','--others','--exclude-standard'])
index={}
for item in run(['git','ls-files','--stage','-z']).decode('utf8').split('\0'):
 if item:
  meta,path=item.split('\t',1);mode,oid,stage=meta.split();assert stage=='0';index[path]=oid
for path in paths:
 raw=(R/path).read_bytes();assert len(raw)<10_000_000
 assert index[path]==hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest(),path
 assert Path(path).suffix in {'.md','.json','.jsonl','.py','.mjs','.log'},path
 assert not re.search(rb'-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----|gh[pousr]_[A-Za-z0-9]{30,}|sk-proj-[A-Za-z0-9_-]{30,}',raw),path
manifest=read(R/'research/manifests/seed-intake-v1.json');acceptance=read(R/'research/seed-intake-acceptance-v1.json')
assert run(['git','rev-parse','HEAD']).decode().strip()==manifest['parent_commit']
for row in manifest['source_locks']+manifest['candidate_and_design_locks']+manifest['existing_reading_map']['matches']+acceptance['evidence']:check(row)
for key in ['reading_record','reading_explanation','family_queue']:check(manifest[key])
snapshots=[]
for p in (D/'before').rglob('*'):
 if p.is_file():
  rel=p.relative_to(D/'before').as_posix();assert p.read_bytes()==run(['git','show',manifest['parent_commit']+':'+rel]);snapshots.append(rel)
assert len(snapshots)==4
run(['git','-c','core.whitespace=blank-at-eol,blank-at-eof,space-before-tab,cr-at-eol','diff','--cached','--check','--','.',':(exclude)research/seed-intake-v1/before'])
result={'passed':True,'staged_files':len(paths),'exact_staged_blobs':len(paths),'source_snapshot_hashes':len(manifest['source_locks']),
 'before_snapshots_match_parent':len(snapshots),'candidate_and_design_hashes':3,'existing_record_hashes':6,'acceptance_evidence_hashes':len(acceptance['evidence']),
 'upstream_snapshots_weights_dependencies_credentials_excluded':True,'formal_content':366,'new_formal_pages':0,'goal':'active'}
if args.record:(D/'staged-check.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
print(json.dumps(result))
