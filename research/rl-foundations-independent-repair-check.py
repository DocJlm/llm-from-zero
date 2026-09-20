"""Repeat only the four confirmed bad-copy cases against root's repaired verifier."""
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[1]
LAB=ROOT/'labs/58-policy-gradient-tree'
READING=ROOT/'research/reading'
OUTPUT=READING/'rl-foundations-independent-repair-results.json'


def load(p):return json.loads(p.read_text(encoding='utf-8'))
def digest(p):return sha256(p.read_bytes()).hexdigest()


def main():
    if OUTPUT.exists():raise FileExistsError(OUTPUT)
    frozen=load(READING/'rl-foundations-course-freeze.json')
    mapping={f'labs/58-policy-gradient-tree/{name}':f'research/reading/rl-foundations-independent-original/{name}'
             for name in ('README.md','verify_saved.py')}
    preserved=[]
    for entry in frozen['products']+frozen['dependencies']:
        actual=ROOT/mapping.get(entry['path'],entry['path'])
        assert digest(actual)==entry['sha256'] and actual.stat().st_size==entry['bytes'],entry['path']
        preserved.append({'original_path':entry['path'],'actual_path':actual.relative_to(ROOT).as_posix(),'sha256':digest(actual)})
    live={name:digest(LAB/name) for name in ('README.md','verify_saved.py')}
    source=LAB/'outputs/cpu-formal-v1'
    formal_before={p.name:digest(p) for p in source.glob('*.json')}
    def verify(dest):
        command=[sys.executable,'-B','-X','utf8',str(LAB/'verify_saved.py'),str(dest)]
        p=subprocess.run(command,cwd=ROOT.parent,capture_output=True,text=True,encoding='utf-8',check=False)
        return {'command':command,'returncode':p.returncode,'stdout':p.stdout,'stderr':p.stderr}
    baseline=verify(source)
    assert baseline['returncode']==0,baseline
    stdout=json.loads(baseline['stdout'])
    assert stdout['checks']==30 and stdout['finite_difference_coordinates']==18
    assert stdout['checkpoints_matched_to_first_steps']==3
    old_cases=load(READING/'rl-foundations-independent-results.json')['counterexamples']
    workspace=ROOT/'research/rl-foundations-independent-tmp'
    temp=Path(tempfile.mkdtemp(prefix='repaired-',dir=workspace)).resolve()
    results=[]
    try:
        for old in old_cases:
            dest=temp/old['case'];dest.mkdir()
            for p in source.glob('*.json'):shutil.copy2(p,dest/p.name)
            altered=load(dest/old['file']);cursor=altered
            for key in old['field_path'][:-1]:cursor=cursor[key]
            assert cursor[old['field_path'][-1]]==old['before']
            cursor[old['field_path'][-1]]=old['after']
            (dest/old['file']).write_text(json.dumps(altered,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
            result=verify(dest)
            assert result['returncode']!=0,result
            expected=('Checkpoint differs from its first step' if old['case'].startswith('step1_') else
                      'Replay recipe mismatch' if old['case']=='resumed_recipe_changed' else 'Replay software mismatch')
            assert expected in result['stderr'],result
            results.append({'case':old['case'],'field_path':old['field_path'],'before':old['before'],'after':old['after'],
                            'expected_rejection':expected,**result})
    finally:
        assert temp.is_relative_to(workspace.resolve()) and temp.parent==workspace.resolve()
        shutil.rmtree(temp)
    assert live=={name:digest(LAB/name) for name in live}
    assert formal_before=={p.name:digest(p) for p in source.glob('*.json')}
    payload={'status':'passed','original_passed':baseline,'bad_copies_rejected':results,
             'new_source_identities':live,'historical_author_freeze_mapping':preserved,
             'formal_saved_files_unchanged':formal_before,'script_sha256':digest(Path(__file__)),
             'scope':'Original saved report passes repaired verifier from foreign cwd; exactly four previously accepted bad copies now reject. Historical 25 products/one dependency checked with two archived-file mappings. No optimizer step, no rerun of the eight earlier mathematics checks.'}
    with OUTPUT.open('x',encoding='utf-8') as f:
        json.dump(payload,f,ensure_ascii=False,indent=2);f.write('\n')
    print(json.dumps({'status':'passed','bad_copies_rejected':len(results),'original_checkpoints_matched':3,
                      'historical_products':len(frozen['products']),'historical_dependencies':len(frozen['dependencies']),
                      'formal_outputs_unchanged':len(formal_before)}))


if __name__=='__main__':main()
