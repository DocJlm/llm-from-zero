from pathlib import Path
import argparse,hashlib,json,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent
p=argparse.ArgumentParser();p.add_argument('--record',action='store_true');a=p.parse_args()
def run(cmd):return subprocess.run(cmd,cwd=R,capture_output=True,check=True).stdout
def lock(p):return {'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
paths=run(['git','diff','--cached','--name-only','-z']).decode('utf8').strip('\0').split('\0')
singles={'HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json',
         'research/reading/reservation-translation-run-v1.md','research/manifests/reservation-translation-run-v1.json','research/reservation-translation-run-acceptance-v1.json'}
assert paths and all(x in singles or x.startswith(('labs/156-reservation-translation/','research/reservation-translation-run-v1/')) for x in paths)
assert not run(['git','diff','--name-only']) and not run(['git','ls-files','--others','--exclude-standard'])
index={}
for item in run(['git','ls-files','--stage','-z']).decode('utf8').split('\0'):
    if item:
        meta,path=item.split('\t',1);mode,oid,stage=meta.split();assert stage=='0';index[path]=oid
weights=[]
for path in paths:
    data=(R/path).read_bytes();assert index[path]==hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest(),path
    assert len(data)<100_000_000 and 'checkpoint.pt' not in path,path
    assert not path.startswith(('.references/','.venv','node_modules/')) and not path.endswith(('.env','.pem','.key','.safetensors'))
    if path.endswith('.pt'):
        assert (path.startswith('labs/156-reservation-translation/runs/run-v1/') and path.endswith('/model.pt')) or path=='labs/156-reservation-translation/queue-package-v1/model.pt'
        weights.append(path)
manifest=json.loads((R/'research/manifests/reservation-translation-run-v1.json').read_text('utf8'))
for row in manifest['lab_files']:assert lock(R/row['path'])==row,row['path']
accept=json.loads((R/'research/reservation-translation-run-acceptance-v1.json').read_text('utf8'))
for row in accept['evidence']:assert lock(R/row['path'])==row,row['path']
snapshots=['HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json']+[
           'labs/156-reservation-translation/'+name for name in ['README.md','NEURAL_GUIDE.md','reservation_train.py','train_cli.py']]
for path in snapshots:assert (D/'before'/path).read_bytes()==run(['git','show','HEAD:'+path]),path
cmd=['git','-c','core.whitespace=blank-at-eol,blank-at-eof,space-before-tab,cr-at-eol','diff','--cached','--check','--','.',':(exclude)research/reservation-translation-run-v1/before']
run(cmd)
result={'passed':True,'staged_files':len(paths),'exact_staged_blobs':len(paths),'lab_file_hashes':len(manifest['lab_files']),
        'acceptance_evidence_hashes':len(accept['evidence']),'before_snapshots_match_parent':len(snapshots),'working_tree_matches_index':True,
        'original_selected_model_files':weights,'optimizer_checkpoints_excluded':True,'upstream_weights_included':False,'whitespace_command':cmd,
        'scope':'private run-layer progress backup; full training, F, PTQ and formal acceptance pending','goal':'active'}
if a.record:
    with (D/'staged-check.json').open('x',encoding='utf8',newline='\n') as f:json.dump(result,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps({k:v for k,v in result.items() if k!='original_selected_model_files'},ensure_ascii=False))
