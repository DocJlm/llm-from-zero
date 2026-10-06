"""Run the new chapter's literal CLI recipes in a fresh installed environment.

No server, model, source import, or browser is started. The failed replay is an
expected reader exercise. A fresh output directory retains every command log.
"""
import argparse
import base64
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', required=True)
    args = parser.parse_args()
    root = Path.cwd().resolve()
    out = (root / args.out).resolve()
    out.mkdir(parents=True, exist_ok=False)
    source = root / 'research/reading/application-delivery-course-candidate.md'
    blocks = re.findall(r'```([^\n]*)\n(.*?)\n```', source.read_text(encoding='utf-8'), re.S)
    wheel = root / 'labs/96-assistant-delivery/results/release-build-v6/llm_study_assistant-0.1.0.dev1-py3-none-any.whl'
    def identity(p):
        b = p.read_bytes()
        return dict(path=str(p), bytes=len(b), sha256=hashlib.sha256(b).hexdigest())
    def save(name, value):
        (out / name).write_text(json.dumps(value, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    save('inputs.json', dict(chapter=identity(source), wheel=identity(wheel), driver=identity(Path(__file__).resolve())))
    env = os.environ.copy()
    for key in ('PYTHONPATH', 'PYTHONHOME'):
        env.pop(key, None)
    env['PATH'] = str(Path(sys._base_executable).parent) + os.pathsep + env['PATH']
    pwsh = shutil.which('pwsh')
    assert pwsh
    commands = []
    report = dict(passed=False, models=0, browser_started=False, server_started=False)
    with tempfile.TemporaryDirectory(prefix='lab96-course-reader-') as temporary:
        base = Path(temporary).resolve()
        report['temporary_root'] = str(base)
        shutil.copyfile(wheel, base / wheel.name)
        def run_ps(name, text):
            p = base / (name+'.ps1')
            full = "$ErrorActionPreference = 'Stop'\n[Console]::OutputEncoding = [Text.UTF8Encoding]::new($false)\n"+text+'\n'
            p.write_text(full, encoding='utf-8-sig')
            shutil.copyfile(p, out / p.name)
            result = subprocess.run([pwsh,'-NoProfile','-File',str(p)],cwd=base,env=env,
                                    capture_output=True,timeout=180)
            (out/(name+'.stdout')).write_bytes(result.stdout)
            (out/(name+'.stderr')).write_bytes(result.stderr)
            commands.append(dict(name=name,returncode=result.returncode,script=identity(out/p.name)))
            save('commands.json',commands)
            assert result.returncode == 0,(name,result.returncode,result.stderr.decode('utf-8',errors='replace')[-1000:])
        # Omit only the interactive serve line; no terminal token is produced.
        start = '\n'.join(blocks[2][1].splitlines()[:-1])
        run_ps('01-install-init-ask',start)
        run_ps('02-save-and-receipt',blocks[7][1])
        # The exercise explicitly says to adapt the complete save example.
        save_from_example = blocks[7][1].split('$saveInput = ',1)[1]
        save_from_example = '$saveInput = '+save_from_example
        save_from_example = save_from_example.replace('$attemptView.draft.draft_id','$okView.draft.draft_id')
        for old,new in [('delivery-reading','reader-exercise'),('delivery-cli-save','reader-save-one'),('delivery-cli-note','reader-note-one')]:
            save_from_example = save_from_example.replace(old,new)
        # Expected failed replay exits 1. Save actual structured observations
        # inside the same shell, then explicitly exit 0 only after assertions.
        observation = r'''
$utf8 = [Text.UTF8Encoding]::new($false)
function Write-Record($name, $value) {
  [IO.File]::WriteAllText((Join-Path (Get-Location) $name), ($value | ConvertTo-Json -Depth 100), $utf8)
}
if ($badExit -ne 1) { throw 'Expected failed replay exit 1.' }
if ($badView.attempt.status -ne 'failed') { throw 'Expected failed attempt.' }
if ($null -ne $badView.draft) { throw 'Failed replay must not make a draft.' }
Write-Record 'fresh-attempt.json' $okView
Write-Record 'failed-attempt.json' $badView
$receipt = (& $study operation --workspace .\my-study --id reader-save-one --json | Out-String) | ConvertFrom-Json
if ($LASTEXITCODE -ne 0) { throw 'Receipt read failed.' }
$note = (& $study note show --workspace .\my-study --note reader-note-one --json | Out-String) | ConvertFrom-Json
if ($LASTEXITCODE -ne 0) { throw 'Note read failed.' }
Write-Record 'reopened-receipt.json' $receipt
Write-Record 'reopened-note.json' $note
$artifact = $badView.artifacts | Where-Object { $_.role -eq 'fixture_candidate' } | Select-Object -First 1
if ($null -eq $artifact) { throw 'Missing fixture artifact.' }
$rawView = (& $study show --workspace .\my-study --attempt $badView.attempt.attempt_id --artifact $artifact.artifact_id --json | Out-String) | ConvertFrom-Json
Write-Record 'failed-artifact-view.json' $rawView
exit 0
'''
        run_ps('03-exercise-save-reopen-failure',blocks[8][1]+'\n'+save_from_example+'\n'+blocks[9][1]+'\n'+observation)
        for name in ['fresh-attempt.json','failed-attempt.json','reopened-receipt.json','reopened-note.json','failed-artifact-view.json','save-note.json']:
            shutil.copyfile(base/name,out/name)
        python = base/'.reader-env/Scripts/python.exe'
        probe = "import json,sys,llm_study_assistant;print(json.dumps({'prefix':sys.prefix,'module':llm_study_assistant.__file__}))"
        r = subprocess.run([str(python),'-I','-c',probe],cwd=base,env=env,capture_output=True,check=True,timeout=30)
        installed = json.loads(r.stdout)
        assert Path(installed['module']).is_relative_to(Path(installed['prefix']))
        save('installed-environment.json',installed)
        # Validate observations against full inputs and actual raw bytes.
        good = json.loads((out/'fresh-attempt.json').read_text(encoding='utf-8'))
        bad = json.loads((out/'failed-attempt.json').read_text(encoding='utf-8'))
        assert good['attempt']['status']=='completed' and good['attempt']['request']['mode']=='extract'
        assert good['packet']['evidence'] and good['check']['mechanical_pass']
        assert [x for x in bad['check']['layers'] if x['status']=='rejected'][0]['code']=='duplicate_json_key'
        assert all(x['status']=='not_run' for x in bad['check']['layers'][2:])
        artifact = next(x for x in bad['artifacts'] if x['role']=='fixture_candidate')
        assert artifact['complete'] and artifact['byte_count']==81
        assert artifact['sha256']=='40e842fe14797904c696d21f581514307c78d31ee2bcfcf376de85623abac53c'
        receipt = json.loads((out/'reopened-receipt.json').read_text(encoding='utf-8'))
        note = json.loads((out/'reopened-note.json').read_text(encoding='utf-8'))
        assert receipt['outcome']=='committed' and receipt['result_revision']==1
        assert note['note']['operation_id']==receipt['operation_id']=='reader-save-one'
        assert note['note']['note_id']==receipt['target_id']=='reader-note-one'
        assert note['note']['revision']==1 and note['note']['draft_id']==good['draft']['draft_id']
        report.update(passed=True,installed_prefix=installed['prefix'],
                      fresh_attempt=good['attempt']['attempt_id'],failed_attempt=bad['attempt']['attempt_id'],
                      failed_replay_exit=1,reopened_note='reader-note-one',reopened_revision=1,
                      note_receipt_same_identity=True,raw_bytes=81,raw_sha256=artifact['sha256'])
    report['temporary_root_removed'] = not Path(report['temporary_root']).exists()
    save('report.json',report)
    print(json.dumps(report,ensure_ascii=False))


if __name__ == '__main__':
    main()
