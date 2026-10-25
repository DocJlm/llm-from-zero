from pathlib import Path
import argparse,hashlib,json,subprocess

R=Path(__file__).resolve().parents[2];D=Path(__file__).parent
parser=argparse.ArgumentParser();parser.add_argument('--record',action='store_true');args=parser.parse_args()
def run(cmd):return subprocess.run(cmd,cwd=R,capture_output=True,check=True).stdout
def lock(p):return {'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
paths=run(['git','diff','--cached','--name-only','-z']).decode('utf8').strip('\0').split('\0')
singles={'HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json',
 'research/reading/reservation-translation-data-v1.md','research/manifests/reservation-translation-data-v1.json','research/reservation-translation-data-acceptance-v1.json'}
assert paths and all(p in singles or p.startswith(('labs/156-reservation-translation/','research/reservation-translation-data-v1/')) for p in paths)
assert not run(['git','diff','--name-only']), 'unstaged tracked changes'
assert not run(['git','ls-files','--others','--exclude-standard']), 'untracked files'
index={}
for item in run(['git','ls-files','--stage','-z']).decode('utf8').split('\0'):
    if item:
        meta,path=item.split('\t',1);mode,oid,stage=meta.split();assert stage=='0';index[path]=oid
for path in paths:
    data=(R/path).read_bytes();sha=hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()
    assert index[path]==sha,path
    assert not path.startswith(('.references/','.venv','node_modules/')) and not path.endswith(('.pt','.safetensors','.env','.pem','.key'))
manifest=json.loads((R/'research/manifests/reservation-translation-data-v1.json').read_text('utf8'))
for row in manifest['lab_files']:assert lock(R/row['path'])==row,row['path']
acceptance=json.loads((R/'research/reservation-translation-data-acceptance-v1.json').read_text('utf8'))
for row in acceptance['evidence']:assert lock(R/row['path'])==row,row['path']
before=D/'before'
for path in singles & {'HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json'}:
    assert (before/path).read_bytes()==run(['git','show','HEAD:'+path]),path
command=['git','-c','core.whitespace=blank-at-eol,blank-at-eof,space-before-tab,cr-at-eol','diff','--cached','--check','--','.',':(exclude)research/reservation-translation-data-v1/before']
run(command)
result={'passed':True,'staged_files':len(paths),'exact_staged_blobs':len(paths),'lab_file_hashes':len(manifest['lab_files']),
 'acceptance_evidence_hashes':len(acceptance['evidence']),'before_snapshots_match_parent':4,'working_tree_matches_index':True,
 'whitespace_command':command,'raw_snapshot_and_process_bytes_preserved':True,'no_dependency_or_weight_files':True,
 'scope':'private progress backup; no model training or public release','goal':'active'}
if args.record:
    with (D/'staged-check.json').open('x',encoding='utf8',newline='\n') as f:json.dump(result,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps(result,ensure_ascii=False))
