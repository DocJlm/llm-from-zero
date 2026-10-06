"""Audit the completed, explicitly scoped installed-browser evidence without replaying it."""
import hashlib
import json
from pathlib import Path
import zipfile

ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT/'labs/96-assistant-delivery'
OUT = ROOT/'research/application-review-fixes-v1'

def read(p): return json.loads(p.read_bytes())
def identity(p):
    raw = p.read_bytes()
    return dict(path=p.relative_to(ROOT).as_posix(), bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())
def write(p, value):
    with p.open('x', encoding='utf-8') as f: json.dump(value, f, ensure_ascii=False, indent=2); f.write('\n')

release = LAB/'results/release-build-v7'
build = read(release/'report.json'); assert build['passed']
wheel = next(release.glob('*.whl'))
with zipfile.ZipFile(wheel) as archive:
    manifest_raw = archive.read('llm_study_assistant/package-manifest.json')
    manifest = json.loads(manifest_raw)
    for item in manifest['files']:
        raw = archive.read('llm_study_assistant/'+item['path'])
        assert len(raw) == item['bytes'] and hashlib.sha256(raw).hexdigest() == item['sha256']
        assert raw == (LAB/'src/llm_study_assistant'/item['path']).read_bytes()

versions = {}
for version in ['v1', 'v2', 'v3']:
    folder = LAB/'results'/('independent-review-installed-'+version)
    actions = [json.loads(x) for x in (folder/'actions.jsonl').read_text(encoding='utf-8').split('\n') if x]
    numbered = {x['sequence']:x for x in actions if 'sequence' in x}
    assert read(folder/'input-identity.json')['wheel_sha256'] == identity(wheel)['sha256']
    installed = actions[0]
    assert installed['package_manifest'] == hashlib.sha256(manifest_raw).hexdigest()
    assert 'site-packages' in installed['module']
    assert all(x['exit_code'] == 0 for x in read(folder/'setup.json'))
    failures = [{k:r[k] for k in ['sequence','command','exit_code','stderr']} for r in numbered.values() if r['exit_code']]
    current = dict(status='partial', commands=len(numbered), helper_failures=failures,
                   wheel=identity(wheel), package_manifest_sha256=installed['package_manifest'],
                   installed_module=installed['module'], actual_models=0,
                   service_closed=any(x.get('http_closed') and x.get('scheduler_closed') for x in actions))
    if version == 'v1':
        observation = json.loads(numbered[19]['stdout'])
        assert not observation['attemptPanel'] and not observation['saveForm'] and '读取连接中断' in observation['error']
        current.update(adopted={'failed_selection_withdraws_old_view':observation},
            limitation='Ended at wrong #query selector, then checkpoint helper used unsupported notes table. No complete-run claim.')
    elif version == 'v2':
        cross, pending, bom = [json.loads(numbered[n]['stdout']) for n in [37,48,67]]
        assert cross == dict(editorTitle='B 的已有笔记', historyCount=1, pendingButton=False, question='', title='复核任务 B', topK='3')
        assert pending['originalRequestId'] == pending['visibleRequestId']
        before, after = [read(folder/(name+'.json')) for name in ['before-pending-retry','after-pending-retry']]
        ids = lambda v: sorted(a['attempt']['attempt_id'] for a in v['attempts'])
        assert ids(before) == ids(after) and len(after['attempts']) == 4
        matching = [a for a in after['attempts'] if a['attempt']['request_id'] == pending['originalRequestId']]
        assert len(matching) == 1 and matching[0]['attempt']['task_id'] == 'review-a' and matching[0]['attempt']['request']['top_k'] == 5
        assert bom['bom'] == 65279 and bom['bytes'] == 580 and bom['sha256'] == '110998386eca41042cc44701b2c36c4045500f1a5cf019e6ea8a76a2b9dfbc33'
        assert current['service_closed']
        current.update(adopted=dict(cross_task_edit=cross, pending_retry=pending, same_attempts_before_after=ids(after), native_copy_and_paste=bom),
            limitation='Artifact endpoint was explicitly replaced with saved N38 bytes to test actual UI/clipboard. Not a new model or N38 HTTP run. Later resave navigation/checks failed; saved-b-revision-2 filename is only a requested checkpoint label, actual note remains revision1. External recovery interleaved with queued close and also failed. Do not adopt it as a save proof.')
        current['navigation_recovery_log'] = identity(folder/'native-navigation-recovery.jsonl')
    else:
        assert len(numbered) == 40 and not failures and current['service_closed']
        observed = next(x for x in actions if x.get('save_check_passed'))
        assert observed['task_id'] == 'review-b' and observed['note_id'] == 'review-note-b' and observed['revision'] == 2
        final = read(folder/'final.json')
        assert len(final['attempts']) == 3 and final['notes'][0]['revision'] == 2
        assert final['notes'][0]['task_id'] == 'review-b'
        current.update(status='passed_scoped_save_check', adopted=dict(cross_task_save=observed, final_note_metadata=final['notes']),
                       limitation='Sequential browser driver for cross-task edit/save only; not a rerun of original 120 product case positions.')
    current['artifacts'] = [identity(p) for p in sorted(folder.iterdir()) if p.is_file() and p.name != 'report.json']
    write(folder/'report.json', current); versions[version] = current

report = dict(passed=True, scope='targeted repairs accepted across v1 partial, v2 partial and v3 scoped success on the same v7 wheel',
              current_package_members_match_wheel=len(manifest['files']), package_manifest_sha256=hashlib.sha256(manifest_raw).hexdigest(),
              wheel=identity(wheel), original_product_matrix_rerun=False, actual_model_calls=0,
              evidence={v:identity(LAB/'results'/('independent-review-installed-'+v)/'report.json') for v in versions},
              UI_source=identity(LAB/'ui/src/StudyAssistant.vue'), CLI_source=identity(LAB/'src/llm_study_assistant/cli.py'),
              limitations=['Explicit authored fetch faults and N38 artifact response substitution; no real generation/tokenizer.',
                           'v2 failed save extension is retained, replaced by independently completed v3 save evidence.',
                           'Native clipboard roundtrip verified only on this browser/OS path.',
                           'v1 closes browser, but its own final checkpoint failed; v2/v3 positively report HTTP/scheduler closure.'])
write(OUT/'installed-acceptance.json', report)
print(json.dumps({k:report[k] for k in ['passed','current_package_members_match_wheel','package_manifest_sha256','actual_model_calls']}))
