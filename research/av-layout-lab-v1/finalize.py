from pathlib import Path
from collections import Counter
import hashlib
import json
import subprocess
import zipfile

R = Path(__file__).resolve().parents[2]
D = Path(__file__).resolve().parent
L = R / 'labs/141-av-layout'


def read(p):
    return json.loads(p.read_bytes())


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def pack(o):
    return (json.dumps(o, ensure_ascii=False, indent=2) + '\n').encode()


def record(p):
    return {'path': p.relative_to(R).as_posix(), 'bytes': p.stat().st_size, 'sha256': sha(p)}


parent = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=R, text=True).strip()
assert parent == read(D / 'start.json')['parent_commit']
assert not subprocess.check_output(['git', 'diff', 'HEAD', '--name-only', '--', 'docs', 'tests'], cwd=R).strip()
assert not subprocess.check_output(['git', 'diff', 'HEAD', '--name-only', '--', 'labs'], cwd=R).strip()
assert not (R / 'research/av-layout-lab-acceptance-v1.json').exists()
maintenance = ['HANDOFF.md', 'research/implementation-log.md', 'research/model-source-inbox.json', 'research/first-edition-remaining-20261021.md']
for name in maintenance:
    assert (R / name).read_bytes() == (D / 'before' / name).read_bytes()

data = read(L / 'data-check-v1/results.json')
assert data['passed'] and data['counts']['worlds'] == 192 and data['counts']['requests'] == 768
assert data['counts']['assets'] == 960 and data['counts']['splits_worlds'] == {'train': 128, 'dev': 32, 'test': 32}
assert len(data['negative_cases']) == 14 and all(x['rejected'] for x in data['negative_cases'])
ref = read(L / 'reference-v1/results.json')
assert ref['passed'] and ref['layout_cases'] == 24 and ref['frame_cases'] == 400
rc = Counter(x['case'] for x in ref['checks'])
assert rc['frame-resample'] == 16 and rc['constant-velocity-flow'] == 9
assert len(ref['negative_cases']) == 14 and all(x['rejected'] for x in ref['negative_cases'])
up = read(D / 'upstream-check.json')
assert up['passed'] and up['checks'] == len(up['records']) == 231
assert all(x['passed'] for x in up['records'])
for x in up['source_functions']:
    assert sha(R / x['path']) == x['sha256']
    assert x['lines'][1] <= len((R / x['path']).read_text(encoding='utf8').splitlines())

model = read(L / 'model-check-v2/results.json')
calls = {'forward': 16, 'backward': 11, 'optimizer_updates': 6}
assert model['passed'] and model['calls'] == calls and model['parameters'] == 74820
assert len(model['checks']) == 8 and all(x['passed'] for x in model['checks'])
assert len(model['checkpoint_negative_cases']) == 11 and all(x['rejected'] for x in model['checkpoint_negative_cases'])
assert model['longest_contiguous_updates'] == 3
assert model['checks'][1]['max_gradient_error'] == 4.440892098500626e-16
assert model['checks'][2]['gradient_difference'] == 0.43496254076814145
alias = read(D / 'checkpoint-alias-regression.json')
assert alias['passed'] and alias['cases'][0]['shared_tensor_storage'] and not alias['cases'][1]['shared_tensor_storage']
assert alias['cases'][0]['saved_step_after_update'] == 2 and alias['cases'][1]['saved_step_after_update'] == 1
for x in read(D / 'source-v1/manifest.json')['files']:
    assert sha(D / 'source-v1' / x['file']) == x['sha256']
train1, train2 = [read(L / f'smoke-evidence/training-{i}.json') for i in [1, 2]]
assert train1['start_update'] == 0 and train1['end_update'] == train2['start_update'] == 1 and train2['end_update'] == 2
for x in [train1, train2]:
    assert x['calls'] == {'forward': 1, 'backward': 1, 'optimizer_updates': 1}
sample = read(L / 'smoke-evidence/sample.json')
assert sample['model_calls'] == 1 and sample['split'] == 'train' and sample['checkpoint_training_updates'] == 2
assert sha(L / 'tiny_model.py') == sample['model_script_sha256'] and sha(L / 'sample.py') == sample['sampling_script_sha256']
assert read(D / 'sample-metadata-check.json')['old_and_v2_feature_values_identical']
scores = read(L / 'smoke-score-v1/scores.json')
assert scores['samples'] == 1 and scores['event_exact_fraction'] == 0 and scores['rows'][0]['split'] == 'train'
media = read(L / 'material-check-v1/results.json')
assert media['passed'] and media['files_checked'] == 129 and media['frames_checked'] == 124 and not media['actually_listened']
assert len([p for p in (L / 'material-v1').rglob('*') if p.is_file()]) == 130
doc = read(D / 'doc-check.json')
assert doc['passed'] and len(doc['files']) == 3 and sum(x['formulas'] for x in doc['files']) == 3
for x in doc['files']:
    assert sha(R / x['path']) == x['sha256'] and x['sections'] == 8
assert doc['files'][0]['answers'] == doc['files'][2]['answers'] == 6

package = read(D / 'package.json')
assert package['bytes'] == 583872 and package['members'] == 165
assert sha(R / package['path']) == package['sha256'] == 'ba2fa5498043515f191bc05c4db43e02ee0e2f2d36f94d2824676fe8d3b93273'
with zipfile.ZipFile(R / package['path']) as z:
    assert len(z.namelist()) == 165
    for name in z.namelist():
        rel = '/'.join(name.split('/')[1:])
        assert rel and z.read(name) == (L / rel).read_bytes()
external = read(D / 'external-check.json')
assert external['passed'] and external['identical_output_files'] == len(external['files']) == 140
assert len(external['commands']) == 7 and all(x['exit_code'] == 0 for x in external['commands'])
assert external['overwrite_rejected_exit_code'] == 1 and external['existing_output_unchanged']
external_root = Path(external['external_cwd'])
assert read(external_root / 'rerun-model/results.json')['calls'] == calls
for x in external['files']:
    assert sha(external_root / x['output']) == sha(L / x['reference']) == x['sha256']
statuses = []
for p in sorted(D.glob('*.status.json')):
    o = read(p)
    assert o['exit_code'] == 0 and Path(o['log']).is_file()
    statuses.append({'path': p.relative_to(R).as_posix(), 'exit_code': o['exit_code']})
assert len(statuses) == 16
all_calls = Counter()
for c in [read(L / 'model-check-v1/results.json')['calls'], model['calls'], read(external_root / 'rerun-model/results.json')['calls'], alias['total_additional_calls'], train1['calls'], train2['calls'], {'forward': 2}]:
    all_calls.update(c)
assert dict(all_calls) == {'forward': 56, 'backward': 39, 'optimizer_updates': 24}

old = []
batches = [x['batch'] for x in read(R / 'research/minimax-m3-formal-v1/asset-check.json')['old_cache']] + ['minimax-h3-primary-v1']
for batch in batches:
    rows = read(R / 'research' / batch / 'cache-file-index.json')
    for x in rows:
        assert sha(R / x['path']) == x['sha256']
    old.append({'batch': batch, 'files_unchanged': len(rows)})
assert sum(x['files_unchanged'] for x in old) == 1023
for name, count in [('lab140-before.json', 36), ('final-source-lock.json', 53)]:
    rows = read(R / 'research/minimax-m3-formal-v1' / name)
    assert len(rows) == count
    for x in rows:
        assert sha(R / x['path']) == x['sha256']
sources = read(D / 'source-acquisition.json')
assert len(sources) == 1 and sources[0]['status'] == 200 and sha(R / sources[0]['path']) == sources[0]['sha256']
cache = [record(R / sources[0]['path'])]
prefix = '.references/minimax-h3-primary-v1/diffusers/src/diffusers/modular_pipelines/minimax_h3/'
specs = [
    (prefix + 'before_encoder.py', [[1, 518]], 'full_text_read', 'Independent reference geometry; distinct keyframe transforms; explicitFPS and THWC/TCHW; same-rate crop/upmix; no torchaudio resampling executed'),
    (sources[0]['path'], [[1, 318]], 'full_text_read', 'Typed media metadata and from_file/PyAV boundaries; file decode and URL download methods read but not executed'),
    (prefix + 'encoders.py', [[378, 760]], 'partial_text_read', 'Video soundtrack consumes audio label first;2fps pair timestamps; Qwen text/vision distinct from audio VAE; visual posterior sample42 versus audio mode;708-760 truncation closed by separate read'),
    (prefix + 'before_denoise.py', [[454, 1247]], 'partial_text_read', 'Ordered reference spans and target origin; .999 visual versus1 audio condition; prose t=0 differs from call t=1; RNG draw order;887-1015 read separately'),
]
ledger = []
for path, ranges, state, observation in specs:
    p = R / path
    lines = p.read_text(encoding='utf8').splitlines()
    assert all(1 <= a <= b <= len(lines) for a, b in ranges)
    ledger.append({**record(p), 'line_ranges': ranges, 'total_lines': len(lines), 'state': state, 'observation': observation, 'revision': 'd035dcd7cc7c88e0a154609b62887d50bba9fdc2', 'new_source_acquisition': path == sources[0]['path'], 'prior_reading_separate': 'reading/minimax-h3-files-v1.jsonl'})
lab_index = [record(p) for p in sorted(L.rglob('*')) if p.is_file()]
assert len(lab_index) == 166
accept = {
    'date': '2026-10-23', 'parent_commit': parent, 'goal': 'active', 'previous_goal_turn': 'progress',
    'scope': 'Adopted H3 Ref2VA reading,original Lab141 and portable diagnostics; formal integration pending',
    'formal_content_unchanged': 308, 'navigation': 7, 'remote_sources_acquired': 1, 'new_cache_files': 1,
    'source_reading': 'reading/av-layout-lab-files-v1.jsonl', 'reading_states': dict(Counter(x['state'] for x in ledger)),
    'data': data['counts'], 'data_negative_cases': 14,
    'reference': {'layout_cases': 24, 'frame_cases': 400, 'FPS_cases': 16, 'flow_cases': 9, 'negative_cases': 14},
    'upstream_checks': 231, 'upstream_scope': up['scope'], 'new_real_tokenizer_VAE_H3_calls': 0,
    'tiny_model': {'parameters': 74820, 'per_final_diagnostic_calls': calls, 'groups': 8, 'bad_checkpoints': 11, 'longest_contiguous_updates': 3, 'global_micro_gradient_error': model['checks'][1]['max_gradient_error'], 'wrong_mean_gradient_difference': model['checks'][2]['gradient_difference'], 'checkpoint_alias_bug_reproduced_and_fixed': True, 'old_code_and_results_retained': True},
    'total_actual_calls_including_replays': dict(all_calls), 'full_3000_step_training_done': False,
    'smoke': {'training_updates': 2, 'feature_sampling_runs': 2, 'forward_calls_per_sample': 1, 'score_samples': 1, 'split': 'train', 'event_exact_fraction': 0, 'not_a_heldout_or_learning_result': True, 'registered_complete_in_smoke_means_2_steps_only': True},
    'media': {'manifest_members': 129, 'total_files': 130, 'frames_programmatically_decoded': 124, 'visually_viewed_files': ['contact-sheet.png', 'first.png', 'appearance.png'], 'audio_actually_listened': False, 'audio_samples': 165333, 'duration_difference_seconds': media['audio_video_duration_difference_seconds']},
    'drafts': doc['files'], 'strict_KaTeX_formulas': 3, 'package': package,
    'external': {'commands_exit0': 7, 'identical_output_files': 140, 'overwrite_rejected_exit_code': 1, 'output_preserved': True, 'temporary_directory_retained': True, 'cleanup_attempted': False},
    'completed_command_records': statuses, 'all_started_commands_terminal': True,
    'old_cache': old, 'old_cache_files_verified': 1023, 'old_Lab140_files_unchanged': 36, 'old_formal_source_files_unchanged': 53,
    'GPU_DDP_runs': 0, 'full_media_model_generation': 0, 'generation_API_calls': 0, 'weights_downloaded': 0, 'cloud_fees': 0, 'new_dependencies': 0, 'new_agents': 0, 'new_Datawhale_credit': 0,
    'new_site_builds': 0, 'new_browser_sessions': 0, 'new_preview_processes': 0, 'user_B_audio_confirmation_preserved': True,
    'old_policy_blocked_temp_directories_unchanged': True, 'public_release': False, 'full_edition_acceptance': False,
    'next': ['Formal H3/Lab141 pages,interactions,downloads and local site acceptance', 'Music3/Speech/MaxProof,other model families,Datawhale and whole-book acceptance', 'Full training/GPU execution remains optional,not an added release gate'],
}
writes = {
    D / 'cache-file-index.json': pack(cache), D / 'source-reading.json': pack(ledger), D / 'lab-file-index.json': pack(lab_index),
    R / 'research/reading/av-layout-lab-files-v1.jsonl': ''.join(json.dumps(x, ensure_ascii=False) + '\n' for x in ledger).encode(),
    R / 'research/av-layout-lab-acceptance-v1.json': pack(accept),
    R / 'research/manifests/av-layout-lab-v1.json': pack({'date': '2026-10-23', 'parent_commit': parent, 'sources': sources, 'source_acquisition_state_is_at_download_time': True, 'actual_reading': '../reading/av-layout-lab-files-v1.jsonl', 'lab_file_index': '../av-layout-lab-v1/lab-file-index.json', 'package': package, 'drafts': doc['files'], 'old_cache': old}),
}
plan = read(D / 'work-plan.json')
plan['state'] = 'completed_this_batch_formal_integration_pending'
plan['completed'] = ['Four source reading scopes recorded;231 isolated upstream checks', '192 worlds/768 requests/960 assets with14 rejected data mutations', '24 layouts/400 frame counts/16 FPS/9 flows/14 negatives', '74820parameter diagnostics and checkpoint alias bug reproduced/fixed', 'Original material verified;three images viewed;no listening claim', 'Eight-section README and candidate with six answers each;complete eight-section training design', '165member package;seven outside-path commands;140 identical outputs;overwrite rejected']
plan['next'] = accept['next']
writes[D / 'work-plan.json'] = pack(plan)
note = '''

> **最新续作定位（H3 Ref2VA与Lab141）**：2026-10-23，Goal active，父1f286e52。本批完整读before_encoder518/references318行，局部读encoders378–760与before_denoise454–1247；新增1源，其余用旧固定缓存。231项隔离上游检查，原创Lab141为192世界/768请求/960素材；24布局/400帧数/16重采样/9Flow/14拒绝及14数据负例通过。正式仍308内容+7导航。
>
> **真实模型范围**：74820参数原创网络，最终每诊断16前向/11反向/6更新，最长3连续步；微批梯度差4.44e-16，错误均值差.435，11类坏检查点拒绝。另发现并实际复现优化器载入共享旧快照问题，已深复制修复，旧脚本/结果保留。总56前向/39反向/24更新含重放、三次诊断和烟雾检查；两次各1前向特征采样，训练集单样本事件预测错误，不能称质量或学习成功。3000步/多GPU仍完整设计不新增强制实跑。
>
> **素材与便携**：124PNG帧/24fps与双声道32kHz输入程序生成；129文件+清单，实看接触表/首帧/外观3图，新音频未试听。583872B/165成员ZIP SHAba2fa5498043515f191bc05c4db43e02ee0e2f2d36f94d2824676fe8d3b93273，中文空格路径7命令0/140输出同字节/覆盖拒绝1且旧输出不变。README/候选各8节6答案、完整设计8节、3公式严格通过。
>
> **下一步与保护**：从av-layout-lab-v1/model-candidate.md和labs/141-av-layout开始H3/Lab141正式页、交互/下载与站点验收，再Music3/Speech/MaxProof、其他家族/Datawhale/整书公开。详reading/av-layout-lab-v1.md和av-layout-lab-acceptance-v1.json。旧1023缓存/36Lab140/53正式源SHA保持，原docs/tests未改；全部命令终态，无新浏览器预览/依赖/代理/费用/H3执行。B旧音频确认保留，旧策略拒绝目录及新临时目录均原位保留；维护字节保护，持续私有commit/push，未公开/Pages/complete。
>
'''
p = R / 'HANDOFF.md'
raw = p.read_bytes(); i = raw.index(b'\n') + 1
writes[p] = raw[:i] + note.replace('\n', '\r\n').encode() + raw[i:]
tail_sha = hashlib.sha256(writes[p][-12558:]).hexdigest()
assert tail_sha == '1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2'
log = '''

## 2026-10-23 H3 Ref2VA与Lab141原创实验

父1f286e52；新增references.py一源，全读before_encoder518/references318行，encoders378–760和before_denoise454–1247按实际范围记。231隔离上游检查明确状态/小画布/字符分词替身，无Qwen/VAE/H3/异采样率重采样或文件视频解码。原创192世界/768请求/960素材、14数据负例；24布局/400帧数/16FPS/9Flow/14拒绝均通过。

74820参数最终8组梯度/padding/有限差分/恢复检查、11坏检查点；每最终诊断16/11/6，最长3步。初版后发现optimizer载入共享内存快照，旧/新两步对照保留，深复制修复。包括三次诊断/回归/两段训练/两次采样合计56前向39反向24更新，不称连续训练；训练集单个烟雾样本事件错误，未形成学习或留出集结论。README/候选8节6答案、设计8节/三严格公式，完整3000步三seed和多GPU是设计。

原创124帧及WAV素材129文件+清单，程序解码/信号核查，实看3图未听新音频。165成员583872B ZIP从中文空格目录7命令0、140输出同字节；覆盖预期拒绝1且保持输出。旧1023缓存/36Lab140/53正式源SHA保持；正式308+7未改，本批无网站构建/浏览器/预览。完整证据见reading/av-layout-lab-v1.md和av-layout-lab-acceptance-v1.json。

下一H3/Lab141正式集成和本地验收，再其余MiniMax分支/其他家族/Datawhale及全书公开；训练/GPU不新增强制实跑。0费用/依赖/代理/新Datawhale信用，B音频确认沿用，旧策略拒绝目录不重试删除；维护字节保护与私有commit/push，Goal active。
'''
p = R / 'research/implementation-log.md'
writes[p] = p.read_bytes() + log.replace('\n', '\r\n').encode()
p = R / 'research/first-edition-remaining-20261021.md'
raw = p.read_bytes(); i = raw.index(b'\n') + 1
short = '\r\n> 2026-10-23续更：H3采用Ref2VA阅读、Lab141原创192世界/768请求/74820参数有限诊断、完整8节设计及165成员便携包完成本批，包外7命令0/140输出同字节；正式仍308+7。下一H3/Lab141正式页与交互/下载/本地验收，再Music3/Speech/MaxProof、其他家族/Datawhale和整书公开。完整训练/GPU仍设计不新增强制实跑。详reading/av-layout-lab-v1.md。\r\n'
writes[p] = raw[:i] + short.encode() + raw[i:]
p = R / 'research/model-source-inbox.json'
s = p.read_bytes().decode(); nl = '\r\n' if '\r\n' in s else '\n'
a = s.rfind('{', 0, s.index('"family": "MiniMax"'))
obj, n = json.JSONDecoder().raw_decode(s[a:]); end = a + n
entry = next(x for x in obj['entries'] if x['name'] == 'MiniMax-H3 and Hailuo02/2.3 history')
entry.update({'state': 'adopted_Ref2VA_read_original_Lab141_portable_checks_done_formal_pending', 'reading': 'reading/av-layout-lab-v1.md', 'acceptance': 'av-layout-lab-acceptance-v1.json', 'candidate': 'av-layout-lab-v1/model-candidate.md', 'design': '../labs/141-av-layout/training-design.md', 'lab': '../labs/141-av-layout', 'formal_integration': False, 'next': 'Formal H3/Lab141 pages,interactions,downloads and local website acceptance', 'media': 'prior5upstream_static_images;current3original_images_viewed;newWAV_not_listened'})
obj['state'] = 'MiniMax_text_M3_MSA_formal_done_H3_Lab141_ready_formal_audio_MaxProof_remainingfamily_pending'
obj['next'] = 'H3/Lab141正式页、交互/下载/本地验收；再Music3/Speech/MaxProof、其他家族/Datawhale与整书验收公开。'
obj['reading_records'] += ['reading/av-layout-lab-v1.md', 'reading/av-layout-lab-files-v1.jsonl']
obj['last_checked'] = '2026-10-23'
lines = json.dumps(obj, ensure_ascii=False, indent=2).splitlines()
replacement = lines[0] + ''.join(nl + '    ' + line for line in lines[1:])
updated = s[:a] + replacement + s[end:]
assert updated[:a] == s[:a] and updated[a + len(replacement):] == s[end:]
json.loads(updated)
writes[p] = updated.encode()
writes[D / 'maintenance-preservation.json'] = pack({'HANDOFF_first_LF_insertion': True, 'HANDOFF_historical_tail_bytes': 12558, 'HANDOFF_historical_tail_sha256': tail_sha, 'implementation_log_prefix_unchanged': True, 'non_MiniMax_bytes_unchanged': True, 'old_cache_verified': 1023, 'old_Lab140_verified': 36, 'old_formal_source_files_verified': 53})
for p, raw in writes.items():
    assert not p.exists() or p.relative_to(R).as_posix() in maintenance or p == D / 'work-plan.json'
    p.write_bytes(raw)
print(json.dumps({'passed': True, 'formal_content': 308, 'new_sources': 1, 'lab_files': len(lab_index), 'package_members': 165, 'identical_external_outputs': 140, 'actual_calls': dict(all_calls), 'goal': 'active'}))
