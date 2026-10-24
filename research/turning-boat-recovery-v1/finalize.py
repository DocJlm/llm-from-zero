from pathlib import Path
import ast, copy, datetime, hashlib, json, re, subprocess
R = Path(__file__).resolve().parents[2]
D = Path(__file__).resolve().parent
L = R/'labs/152-turning-boat'
def read(path): return json.loads(path.read_bytes())
def rec(path): return {'path': path.relative_to(R).as_posix(), 'bytes': path.stat().st_size, 'sha256': hashlib.sha256(path.read_bytes()).hexdigest()}
def put(path, obj):
    with path.open('x', encoding='utf8', newline='\n') as f:
        json.dump(obj, f, ensure_ascii=False, indent=2)
        f.write('\n')
parent = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=R, text=True).strip()
assert parent == read(D/'start.json')['parent_commit'] == '67acb29342aa734e95cc19ebd8c52f10b8f51948'
failures = {f'generation-check-{arm}-correct-v1.status.json' for arm in ['text', 'replace', 'concat']}
statuses = {p.name: read(p)['exit_code'] for p in D.glob('*.status.json')}
assert {k for k, v in statuses.items() if v != 0} == failures
assert all(statuses[k] == 1 for k in failures)
for label in ['data-roles', 'training-check', 'generation-state-check', 'evaluation-check', 'paired', 'gallery', 'read-audit', 'preservation', 'portable-bootstrap', 'portable-workflow', 'portable-compare', 'package']:
    assert statuses[label+'-v1.status.json'] == 0
for arm in ['text', 'replace', 'concat']:
    for condition in ['correct', 'mirror']:
        assert statuses[f'generation-check-{arm}-{condition}-v2.status.json'] == 0
diagnosis = read(D/'container-identity-diagnosis.json')
assert not diagnosis['production_change_required'] and diagnosis['first_failed_runs_retained'] == 3
for record in read(D/'training-source-v1.json')+read(D/'generation-source-v1.json'):
    assert rec(R/record['path'])['sha256'] == rec(R/record['snapshot'])['sha256'] == record['sha256']
pres = read(D/'preservation-check.json')
assert pres['passed'] and pres['old_cache_files'] == 3124 and len(pres['thirty_one_candidate_locks']) == 31
package = read(D/'package-v1.json')
portable = read(D/'portable-comparison.json')
assert package['passed'] and portable['passed'] and package['members'] == 19382
adopted = read(L/'runtime-adopted-v1.json')
assert adopted['portable']['workflow_jobs'] == 35 and adopted['quality']['strict_success'] == 0

reading = [read(D/'local-framework-reading.json'), read(D/'local-framework-license.json')]
ledger = R/'research/reading/turning-boat-recovery-files-v1.jsonl'
cache = []
with ledger.open('x', encoding='utf8', newline='\n') as f:
    for item in reading:
        path = R/item['path']
        assert rec(path)['sha256'] == item['sha256']
        lines = len(path.read_text(encoding='utf8').splitlines())
        ranges = item['read_ranges']
        assert all(1 <= a <= b <= lines for a, b in ranges)
        row = {**rec(path), 'status': 'partial_text_read', 'read_ranges': ranges, 'lines': lines,
               'kind': 'framework_source' if path.suffix == '.py' else 'license',
               'observation': item['observation'], 'Datawhale_credit': 0, 'whole_file_read': False}
        f.write(json.dumps(row, ensure_ascii=False)+'\n')
        cache.append({**rec(path), 'reading_status': 'partial_text_read', 'read_ranges': ranges})
assert len(cache) == 2
put(D/'cache-file-index.json', cache)
local_tensor = read(D/'local-tensor-index.json')
assert local_tensor['count'] == 508
portable_root = R/'tmp/turning-boat-recovery-v1/portable-workflow-v1'
portable_tensors = [rec(p) for p in sorted(portable_root.rglob('*.pt'))]
assert len(portable_tensors) == 508
put(D/'portable-tensor-index.json', {'files': portable_tensors, 'count': len(portable_tensors), 'local_only': True})
counts = {'train_forwards': 0, 'validation_forwards': 0, 'backwards': 0, 'optimizer_updates': 0, 'generation_forwards': 0}
summaries = []
for p in sorted((L/'runtime-results').rglob('summary.json')):
    value = read(p)
    if value.get('kind') == 'training152-v1':
        for k, v in value['physical_counters'].items(): counts[k] += v
    elif value.get('kind') == 'generation152-v1': counts['generation_forwards'] += value['physical_counters']['model_forwards']
    else: continue
    summaries.append(rec(p))
assert counts == {'train_forwards': 144, 'validation_forwards': 768, 'backwards': 144, 'optimizer_updates': 36, 'generation_forwards': 1152}
assert len(summaries) == 81
put(D/'physical-accounting.json', {'local': counts, 'local_completed_model_forwards': 2064,
                                 'portable': portable['portable_physical_counters'], 'portable_completed_model_forwards': 2064,
                                 'combined_forward_calls': 4128, 'combined_backwards': 288, 'combined_optimizer_updates': 72,
                                 'longest_training_updates': 6, 'primary_quality_clips': 48,
                                 'successful_v1_children_counted_once_then_adopted': True, 'summary_files': summaries})
evidence = {}
for label in ['data-roles-v1', 'training-check-v1', 'generation-state-check-v1', 'evaluation-check-v1', 'paired-v1', 'read-audit-v1']:
    p = L/'runtime-results'/label/'report.json'
    assert read(p)['passed']
    evidence[label] = rec(p)
quality = []
recoveries = []
for arm in ['text', 'replace', 'concat']:
    for condition in ['correct', 'mirror']:
        p = L/'runtime-results'/f'evaluate-{arm}-{condition}-v1/result.json'
        result = read(p)
        assert result['counts'] == {'protocol_valid': 8, 'first_source_exact': 8, 'appearance_all': 0, 'background_all': 0, 'turn_order': 0, 'path_exact': 0, 'strict_success': 0}
        assert not result['model_module_in_process'] and not result['renderer_module_in_process']
        quality.append(rec(p))
        p = L/'runtime-results'/f'generation-check-{arm}-{condition}-v2/report.json'
        assert read(p)['passed']
        recoveries.append(rec(p))
put(D/'primary-quality-and-recovery.json', {'primary_score_files': quality, 'recovery_reports': recoveries,
                                          'quality_clips': 48, 'strict_success': 0, 'partial_pauses': 30, 'full_continuations': 6})
candidate = D/'candidates/lab-turning-boat.md'
body = candidate.read_text(encoding='utf8')
assert len(re.findall(r'^## \d+\.', body, re.M)) == 8 and body.count('<details>') == body.count('</details>') == 6 and '候选v2' in body
links = []
for p in [candidate, L/'README.md', L/'SOURCES.md', L/'training-design.md']:
    for target in re.findall(r'\]\(([^)\s]+)\)', p.read_text(encoding='utf8')):
        if target.startswith(('https:', 'http:', '#')): continue
        assert (p.parent/target).resolve().is_file(), (str(p), target)
        links.append({'from': p.relative_to(R).as_posix(), 'target': target})
put(D/'authored-static-check.json', {'passed': True, 'candidate': rec(candidate), 'sections': 8, 'answers': 6,
                                   'local_links': links, 'candidate_formal': False,
                                   'all_current_Lab_python_parsed': len(list(L.glob('*.py')))})
for p in L.glob('*.py'): ast.parse(p.read_text(encoding='utf8'))
maintenance = ['HANDOFF.md', 'research/implementation-log.md', 'research/model-source-inbox.json', 'research/first-edition-remaining-20261021.md']
for name in maintenance: assert (R/name).read_bytes() == (D/'before'/name).read_bytes(), name
note = f'''
> **最新续作定位（Lab152完整CPU流程完成）**：2026-10-25，Goal active，父{parent[:8]}。三组6与2+4完整训练状态各179张量一致；30暂停点/6完整续跑、40训练坏状态、42生成坏状态/7文件变更、26评分文件反例及实际读取审计完成。详reading/turning-boat-recovery-v1.md与turning-boat-recovery-acceptance-v1.json。
>
> **实际结果与包外证据**：48主要输出协议/复制首帧通过，外观/背景/顺序/路径/严格成功全0；text两条件同，其他两组有数值响应。包外35步骤（34成功+1预期覆盖拒绝），624PNG/58文件同，当前19382成员34997874B包已逐成员核验。原核心重建16394数据本批重哈希复用；本地2064前向/144反向/36更新，包外同量，最长6步，完整2000步/三种子/GPU仍设计。
>
> **直接下一与保持**：按turning-boat-recovery-v1/adoption-next.md接视频模型/两带读/Lab四正式页和交互。正式341+7不变；3124旧缓存/65历史/31锁/旧Lab含5223 Lab151与16484核心Lab152/324正式源/303旧张量保持，3说明有before，新增.pt精确排除。新2本地框架快照仅部分读；508本地/508包外pt只本地。首次容器根名比较失败保留，原数值/PNG无分歧，未改生产代码。无新GPU/推理API/下载权重/安装/代理/费用/Datawhale信用，无新browser/preview，旧Chrome空白页关闭未知；旧试听/审阅不扩。所有既定范围继续，私有备份，未complete。
>

'''
changes = {}
for name in ['HANDOFF.md', 'research/first-edition-remaining-20261021.md', 'research/implementation-log.md']:
    p = R/name
    before = p.read_bytes()
    nl = '\r\n' if b'\r\n' in before else '\n'
    addition = ('\n\n## 2026-10-25 Lab152训练生成恢复与文件评分\n'+note) if name.endswith('implementation-log.md') else note
    if name.endswith('implementation-log.md'): addition = addition.rstrip('\n')+'\n'
    data = addition.replace('\n', nl).encode()
    pos = len(before) if name.endswith('implementation-log.md') else before.index(b'\n')+1
    p.write_bytes(before[:pos]+data+before[pos:])
    assert p.read_bytes()[:pos]+p.read_bytes()[pos+len(data):] == before
    changes[name] = {'before_sha256': hashlib.sha256(before).hexdigest(), 'after_sha256': rec(p)['sha256'],
                     'insertion_offset': pos, 'insertion_bytes': len(data), 'original_bytes_unchanged': True}
p = R/'research/model-source-inbox.json'
raw = p.read_bytes().decode()
expected = copy.deepcopy(json.loads(raw))
family = next(f for f in expected['families'] if f['family'] == '混元 Hunyuan')
old = copy.deepcopy(family)
entry = next(e for e in family['entries'] if e['name'] == '视频与声音')
entry.update(state='video_sources_and_Lab152_CPU_runtime_done_formal_pending_audio_unread',
             next='按turning-boat-recovery-v1/adoption-next.md接视频模型/两带读/Lab152正式页与交互；声音与全部既定范围继续。',
             experiment_implemented=True, experiment_runtime_scope='Original bounded CPU workflow; upstream full models, complete learning and GPU unrun')
entry['experiment_recovery'] = {'lab': 'labs/152-turning-boat', 'reading': 'reading/turning-boat-recovery-v1.md',
                              'acceptance': 'turning-boat-recovery-acceptance-v1.json', 'manifest': 'manifests/turning-boat-recovery-v1.json',
                              'training_state_tensor_leaves_each': 179, 'training_bad_states': 40, 'generation_pauses': 30,
                              'full_generation_continuations': 6, 'generation_bad_states': 42, 'generation_file_changes_rejected': 7,
                              'file_evaluation_cases': 26, 'primary_clips': 48, 'strict_success': 0,
                              'local_forwards': 2064, 'portable_forwards': 2064, 'local_optimizer_updates': 36,
                              'portable_optimizer_updates': 36, 'longest_training_updates': 6, 'package_members': 19382,
                              'portable_jobs': 35, 'new_framework_cache_files': 2, 'framework_full_read_credit': 0,
                              'Datawhale_credit': 0, 'full_learning_GPU': 'design_only', 'formal_integration': False}
family['state'] = 'language_OCR_image_formal_done_video_CPU_experiment_done_formal_pending'
family['next'] = '按turning-boat-recovery-v1/adoption-next.md接视频四正式页与交互，再声音/其余多模态/专用、所有家族、Datawhale、17方向与公开验收。'
family['reading_records'] += ['reading/turning-boat-recovery-v1.md', 'reading/turning-boat-recovery-files-v1.jsonl']
decoder = json.JSONDecoder()
nl = '\r\n' if '\r\n' in raw else '\n'
marker = raw.index('"name": "视频与声音"')
start = raw.rfind('{', 0, marker)
prior, n = decoder.raw_decode(raw[start:])
assert prior == next(e for e in old['entries'] if e['name'] == '视频与声音')
indent = ' '*max(0, len(raw[raw.rfind('\n', 0, marker)+1:marker])-2)
replacement = json.dumps(entry, ensure_ascii=False, indent=2).replace('\n', nl+indent)
raw = raw[:start]+replacement+raw[start+n:]
for key in ['state', 'next']:
    a, b = json.dumps(old[key], ensure_ascii=False), json.dumps(family[key], ensure_ascii=False)
    assert raw.count(a) == 1
    raw = raw.replace(a, b, 1)
fm = raw.index('"family": "混元 Hunyuan"')
kp = raw.index('"reading_records":', fm)
pos = raw.index('[', kp)
prior, n = decoder.raw_decode(raw[pos:])
assert prior == old['reading_records']
indent = ' '*len(raw[raw.rfind('\n', 0, kp)+1:kp])
raw = raw[:pos]+json.dumps(family['reading_records'], ensure_ascii=False, indent=2).replace('\n', nl+indent)+raw[pos+n:]
assert json.loads(raw) == expected
p.write_bytes(raw.encode())
changes['research/model-source-inbox.json'] = {'before_sha256': rec(D/'before/research/model-source-inbox.json')['sha256'],
                                            'after_sha256': rec(p)['sha256'], 'only_entry': '视频与声音',
                                            'other_family_fields_changed': ['state', 'next', 'reading_records'],
                                            'outside_target_ranges_bytes_unchanged': True, 'deep_equality_verified': True}
doc_changes = {f'labs/152-turning-boat/{name}': {'before_path': f'research/turning-boat-recovery-v1/before/labs/152-turning-boat/{name}',
                                              'before_sha256': rec(D/'before/labs/152-turning-boat'/name)['sha256'],
                                              'after_sha256': rec(L/name)['sha256']} for name in ['README.md', 'SOURCES.md', 'training-design.md']}
assert (R/'.gitignore').read_bytes() == (D/'before/.gitignore').read_bytes()+b'labs/152-turning-boat/**/*.pt*\n'
put(D/'maintenance-preservation.json', {'passed': True, 'changes': changes, 'core_Lab152_doc_changes': doc_changes,
                                       'ignore_before_sha256': rec(D/'before/.gitignore')['sha256'], 'ignore_after_sha256': rec(R/'.gitignore')['sha256'],
                                       'ignore_exact_append': 'labs/152-turning-boat/**/*.pt*'})
sources = sorted(D.glob('*.py'))+sorted((D/'training-source-v1').glob('*'))+sorted((D/'generation-source-v1').glob('*'))
sources += [D/'candidates/lab-turning-boat.md', D/'adoption-next.md', R/'research/reading/turning-boat-recovery-v1.md', ledger]
sources += sorted(p for p in L.iterdir() if p.is_file())
assert len({p.resolve() for p in sources}) == len(sources)
put(D/'final-draft-source-lock.json', [rec(p) for p in sources])
manifest = {'date': '2026-10-25', 'parent_commit': parent, 'stage': 'complete_bounded_CPU_runtime',
            'prior_core': 'research/turning-boat-core-acceptance-v1.json', 'adopted_runtime': rec(L/'runtime-adopted-v1.json'),
            'cache_index': rec(D/'cache-file-index.json'), 'reading_ledger': rec(ledger),
            'framework_reading_scope': 'serialization.py 774-800 and LICENSE 1-92 only; whole files not read',
            'reading_full_text_credit': 0, 'Datawhale_credit': 0, 'lab_index': rec(D/'lab-file-index.json'),
            'source_lock': rec(D/'final-draft-source-lock.json'), 'local_tensor_index': rec(D/'local-tensor-index.json'),
            'portable_tensor_index': rec(D/'portable-tensor-index.json'), 'package': rec(D/'package-v1.json'),
            'portable': rec(D/'portable-comparison.json'), 'raw_upstream_and_tensor_containers_committed': False,
            'candidate': rec(candidate)}
put(R/'research/manifests/turning-boat-recovery-v1.json', manifest)
for name in ['physical-accounting.json', 'primary-quality-and-recovery.json', 'container-identity-diagnosis.json',
             'gallery-visual-check.json', 'authored-static-check.json', 'package-v1.json', 'portable-comparison.json',
             'portable-bootstrap.json', 'final-draft-source-lock.json', 'lab-file-index.json', 'local-tensor-index.json', 'portable-tensor-index.json']:
    evidence[name] = rec(D/name)
accept = {'date': '2026-10-25', 'verified_at': datetime.datetime.now(datetime.timezone.utc).isoformat(),
          'parent_commit': parent, 'goal': 'active', 'passed_bounded_CPU_runtime_stage': True,
          'formal_content': 341, 'navigation': 7, 'new_formal_pages': 0,
          'training_state_tensor_leaves_each': 179, 'training_bad_states': 40,
          'generation_pause_cases': 30, 'full_generation_continuations': 6,
          'generation_bad_states': 42, 'actual_generation_file_changes_rejected': 7, 'file_scoring_cases': 26,
          'primary_quality_clips': 48, 'protocol_and_copied_first_frames': 48,
          'appearance_background_order_path_strict_success': 0,
          'local_model_forwards': 2064, 'portable_model_forwards': 2064,
          'combined_backwards': 288, 'combined_optimizer_updates': 72, 'longest_training_updates': 6,
          'physical_replays_not_new_quality_samples': True,
          'portable_jobs': 35, 'portable_expected_output_refusal': 1,
          'primary_PNGs_identical': 624, 'score_log_audit_gallery_files_identical': 58,
          'package_members': 19382, 'package_payload_bytes': 34997874,
          'local_new_tensors': 508, 'portable_new_tensors': 508,
          'initial_checker_failures_retained': sorted(failures), 'production_fix_for_container_issue': False,
          'semantic_normalization_scope': 'Individually verified completed raw container digests and dependent top seal only',
          'source_files_locked': len(sources), 'new_cache_files': 2, 'new_cache_bytes': sum(r['bytes'] for r in cache),
          'partial_framework_source_files_read': 1, 'partial_license_files_read': 1,
          'new_model_paper_repository_full_read_credit': 0, 'Datawhale_credit': 0,
          'full_learning_complete': False, 'upstream_full_model_run': False,
          'GPU': 0, 'inference_APIs': 0, 'downloaded_weights': 0, 'dependencies_installed': 0, 'new_agents': 0, 'fees': 0,
          'static_contact_sheets_viewed': 1, 'neural_future_tiles_viewed': 24, 'full_video_playback_or_audio_hearing': False,
          'new_browser_preview': False, 'old_Chrome_blank_page_closure': 'unknown; no new claim',
          'public_release': False, 'whole_book_complete': False, 'family_complete': False,
          'preservation': rec(D/'preservation-check.json'), 'maintenance': rec(D/'maintenance-preservation.json'),
          'evidence': evidence, 'candidate_pages': 1, 'candidate_sections': 8, 'candidate_answers': 6,
          'next': 'adoption-next.md: video model/two paper/Lab formal pages and interactions, then all remaining approved book scope'}
put(R/'research/turning-boat-recovery-acceptance-v1.json', accept)
print({k: accept[k] for k in ['passed_bounded_CPU_runtime_stage', 'package_members', 'source_files_locked', 'local_new_tensors', 'portable_new_tensors', 'goal']})
