"""Validate the bounded alpha repair, v2 source identity, and archived v1 verifier."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parents[1]
LAB=ROOT/'labs/49-moe-mtp'
OUT=ROOT/'research/reading/moe-mtp-repair-validation-v1'
OUT.mkdir(exist_ok=False)
before=ROOT/'research/reading/moe-mtp-repair-before'
archive=json.loads((before/'manifest.json').read_text(encoding='utf8'))
for entry in archive['files']:
    raw=(ROOT/entry['archive']).read_bytes()
    assert len(raw)==entry['bytes'] and hashlib.sha256(raw).hexdigest()==entry['sha256']
assert len(archive['files'])==10
assert hashlib.sha256((ROOT/'research/reading/moe-mtp-lab-freeze.json').read_bytes()).hexdigest()==archive['original_freeze_sha256']
frozen=json.loads((ROOT/'research/reading/moe-mtp-lab-freeze.json').read_text(encoding='utf8'))
changed={'labs/49-moe-mtp/run.py','labs/49-moe-mtp/check_examples.py','labs/49-moe-mtp/verify_saved.py','labs/49-moe-mtp/README.md'}
for entry in frozen['files']:
    if entry['path'] not in changed:
        raw=(ROOT/entry['path']).read_bytes()
        assert len(raw)==entry['bytes'] and hashlib.sha256(raw).hexdigest()==entry['sha256'],entry['path']
sys.path.insert(0,str(LAB))
from check_examples import alpha_configuration_checks
alpha_checks=alpha_configuration_checks()
assert len(alpha_checks)==2 and all(passed for _,passed in alpha_checks)
environment=dict(os.environ,PYTHONDONTWRITEBYTECODE='1')
def execute(name,args,cwd=ROOT,success=True):
    r=subprocess.run([sys.executable,'-B','-X','utf8',*map(str,args)],cwd=cwd,env=environment,
                     text=True,capture_output=True,encoding='utf8')
    (OUT/(name+'-stdout.txt')).write_text(r.stdout,encoding='utf8')
    (OUT/(name+'-stderr.txt')).write_text(r.stderr,encoding='utf8')
    assert (r.returncode==0)==success,(name,r.returncode,r.stderr)
    return r
v1_path=LAB/'runs/cpu-fixed-v1/report.json'
v2_dir=LAB/'runs/cpu-fixed-v2'
assert not v2_dir.exists()
execute('save-v2',[LAB/'run.py','--output',v2_dir])
v2_path=v2_dir/'report.json'
v1=json.loads(v1_path.read_text(encoding='utf8'))
v2=json.loads(v2_path.read_text(encoding='utf8'))
assert v1.keys()==v2.keys()
for key in v1:
    if key!='sources':assert v1[key]==v2[key],key
new_sources=[key for key in v1['sources'] if v1['sources'][key]!=v2['sources'][key]]
assert set(new_sources)=={'run.py','check_examples.py','verify_saved.py'},new_sources
verify_current=execute('verify-v2-default',[LAB/'verify_saved.py'])
verify_archived=execute('verify-v1-archive',[before/'labs/49-moe-mtp/verify_saved.py',v1_path])
wrong=execute('new-verifier-rejects-old-identity',[LAB/'verify_saved.py',v1_path],success=False)
assert 'AssertionError' in wrong.stderr
digest=hashlib.sha256(v2_path.read_bytes()).hexdigest()
with tempfile.TemporaryDirectory(prefix='moe-mtp-repair-') as directory:
    foreign=Path(directory)
    printed=execute('foreign-cwd-default',[LAB/'run.py'],cwd=foreign)
    assert printed.stdout==v2_path.read_text(encoding='utf8')
    assert list(foreign.iterdir())==[]
    refused=execute('refuse-v2-overwrite',[LAB/'run.py','--output',v2_dir],cwd=foreign,success=False)
    assert 'Refusing to overwrite' in refused.stderr
assert hashlib.sha256(v2_path.read_bytes()).hexdigest()==digest
assert hashlib.sha256(v1_path.read_bytes()).hexdigest()==frozen['formal_report_sha256']
sources=[]
for entry in archive['files']:
    raw=(ROOT/entry['path']).read_bytes()
    sources.append({'path':entry['path'],'before_sha256':entry['sha256'],
                    'after_sha256':hashlib.sha256(raw).hexdigest(),'bytes':len(raw)})
result={'status':'passed','archive_exact_files':10,'unchanged_frozen_files':len(frozen['files'])-len(changed),
        'alpha_regressions':alpha_checks,'formal_v2_sha256':digest,
        'all_v1_v2_values_identical_except_source_identity':True,'changed_report_source_names':new_sources,
        'v2_verify':json.loads(verify_current.stdout),'v1_archive_verify':json.loads(verify_archived.stdout),
        'foreign_cwd_whole_payload_equal':True,'default_foreign_cwd_no_writes':True,
        'overwrite_refused_and_v1_v2_unchanged':True,'new_verifier_rejects_old_identity':True,
        'source_before_after':sources,
        'scope':'Two new configured-alpha regressions; new complete report generation and one foreign-cwd comparison; both version-matched stdlib verifiers. Original32-check driver was not replayed. No training/GPU/site checks.'}
(OUT/'validation.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print(json.dumps(result,ensure_ascii=False,indent=2))
