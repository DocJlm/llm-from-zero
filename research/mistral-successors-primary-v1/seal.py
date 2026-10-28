"""Seal bounded primary reading; keep full-family and whole-book gates open."""
from pathlib import Path
import ast, copy, datetime, hashlib, json, subprocess

R = Path(__file__).resolve().parents[2]
D = Path(__file__).resolve().parent
N = D.name
S = R / '.references' / N
BASE = '8951e45f3ecd646afa93ce6e03403c9fd5b99761'


def read(p):
    return json.loads(p.read_bytes())


def rows(p):
    return [json.loads(s) for s in p.read_text('utf8').splitlines()]


def rec(p):
    b = p.read_bytes()
    return {'path': p.relative_to(R).as_posix(), 'bytes': len(b),
            'sha256': hashlib.sha256(b).hexdigest()}


def check(items):
    for item in items:
        actual = rec(R / item['path'])
        assert all(actual[k] == item[k] for k in ['bytes', 'sha256']), item['path']
    return len(items)


def save(p, obj):
    with p.open('x', encoding='utf8', newline='\n') as f:
        json.dump(obj, f, ensure_ascii=False, indent=2, allow_nan=False)
        f.write('\n')


def git(*args):
    return subprocess.check_output(['git', '-c', 'gc.auto=0', '-c',
                                   'maintenance.auto=false', *args], cwd=R)


assert git('rev-parse', 'HEAD').decode().strip() == BASE
assert not git('diff', 'HEAD', '--name-only').strip()
assert not git('ls-files', '--', '.references').strip()
start = read(D / 'start.json')
for rel in start['before_files']:
    assert (R / rel).read_bytes() == (D / 'before' / rel).read_bytes() == git('show', BASE + ':' + rel)
for item in start['indexes']:
    b = git('ls-files', '-s', '-z', '--', item['path'])
    assert b == (D / (item['name'] + '-index.bin')).read_bytes()
    assert hashlib.sha256(b).hexdigest() == item['sha256']
    assert len(b.rstrip(b'\0').split(b'\0')) == item['records']
assert len(list((R / 'docs/zh-cn').rglob('*.md'))) == 420

early = read(R / 'research/mistral-early-formal-v1/formal-lock.json')
assert check(early['files']) == 35
lab160 = [x for x in early['files'] if x['path'].startswith('labs/160-label-window/')]
assert len(lab160) == 22
catalog = next(x for x in early['maintenance_files'] if x['path'].endswith('/catalog.json'))
assert check([catalog]) == 1
spatial = [x for x in read(R / 'research/seed-spatial-formal-v1/formal-lock.json')['files']
           if not x['path'].endswith('/catalog.json')]
assert check(spatial) == 35
assert check(read(R / 'research/table-reader-font-v1/formal-lock.json')['files']) == 41
old = read(R / 'research/manifests/mistral-intake-v1.json')
assert check(old['primary_sources'] + old['connector_responses'] + old['derived_files']) == 78
oldcode = read(R / 'research/manifests/mistral-early-code-v1.json')
assert check(sum([oldcode[k] for k in ['code_files', 'HF_metadata_and_files', 'images', 'discovery_responses']], [])) == 44

main = rows(D / 'acquired.jsonl')
hf = rows(D / 'hf-acquired.jsonl')
images = read(D / 'images-acquired.json')
originals = main + hf + images
assert len(main) == 9 and len(hf) == 37 and len(images) == 17
assert check(originals) == 63
paths = {x['path'] for x in originals}
assert len(paths) == 63
derived = []
for p in sorted(S.rglob('*')):
    if not p.is_file() or p.relative_to(R).as_posix() in paths:
        continue
    item = rec(p)
    if p.name.endswith('-visible.txt'):
        item.update(kind='HTML_visible_text', parent=(S / (p.name[:-12] + '.html')).relative_to(R).as_posix())
    elif p.name.endswith('-links.json'):
        item.update(kind='HTML_observed_links', parent=(S / (p.name[:-11] + '.html')).relative_to(R).as_posix())
    elif p.suffix == '.txt':
        item.update(kind='PDF_text', parent=(S / 'ministral3-v1.pdf').relative_to(R).as_posix())
    elif p.suffix == '.png':
        item.update(kind='PDF_original_page_render', parent=(S / 'ministral3-v1.pdf').relative_to(R).as_posix())
    else:
        raise AssertionError(p)
    assert item['parent'] in paths, item
    derived.append(item)
assert len(derived) == 38 and check(derived) == 38
assert len(paths | {x['path'] for x in derived}) == 101

journal = rows(R / f'research/reading/{N}.jsonl')
counts = read(D / 'reading-counts.json')
assert len(journal) == counts['journal_records'] == 76
for item in journal:
    check([item['file'] if 'file' in item else item])
    if 'image' in item:
        check([item['image']])
    if 'lines' in item:
        assert len((R / item['file']['path']).read_text('utf8').splitlines()) == item['lines']
        assert item['ranges'] == [[1, item['lines']]]
    if item['state'] == 'byte_identical_alias':
        assert (R / item['file']['path']).read_bytes() == (R / item['canonical']).read_bytes()
assert sum(x['state'] == 'full_page_text_read' for x in journal) == 14
assert sum(x.get('original_page_viewed', False) for x in journal) == 7
assert sum(x['state'] == 'original_image_viewed' for x in journal) == 17
assert sum(x['state'] == 'full_file_text_read' for x in journal) == 23
assert sum(x['lines'] for x in journal if x['state'] == 'full_file_text_read') == 2034
assert sum(x['state'] == 'byte_identical_alias' for x in journal) == 6
assert sum(x['state'] == 'metadata_fields_read' for x in journal) == 9
assert sum(x['state'] == 'full_extracted_visible_text_read' for x in journal) == 7
assert sum(x['lines'] for x in journal if x['state'] == 'full_extracted_visible_text_read') == 460
hf_revisions = {p.parent.name: read(p)['sha'] for p in (S / 'hf').glob('*/metadata.json')}
assert len(hf_revisions) == 8
notes = (R / f'research/reading/{N}.md').read_text('utf8')
assert all(sha in notes for sha in hf_revisions.values())
for item in hf:
    if item['kind'] != 'revision_and_file_inventory':
        assert item['revision'] == hf_revisions[item['repository'].split('/')[-1]]

finite = read(D / 'finite-checks-v1.json')
assert read(D / 'finite-v1.status.json')['exit_code'] == 0
assert finite['passed'] and finite['groups'] == 13 and all(x['passed'] for x in finite['checks'])
assert finite['selected_numeric_cells'] == 452
assert check([finite['source_file'], finite['selected_cells_file']]) == 2
assert finite['full_model_forwards'] == finite['training_steps'] == finite['GPU_calls'] == 0
for p in D.glob('*.py'):
    ast.parse(p.read_text('utf8'), filename=str(p))
assert (D / 'adoption-next.md').is_file()

next_step = '按mistral-successors-primary-v1/adoption-next.md固定并核读Ministral3九变体采用配置及必要实现，解决头宽/变体长度/视觉与缩放字段，再接后续家族、论文和原创实验；其余分支与整书继续。'
state = 'primary_reading_and_bounded_arithmetic_done_adopted_Ministral3_code_and_formal_pending'
summary = {
    'date': '2026-10-28', 'checked_at': datetime.datetime.now(datetime.timezone.utc).isoformat(),
    'parent_commit': BASE, 'previous_goal_turn': 'progress', 'goal_status': 'active', 'state': state,
    'report': 'https://arxiv.org/abs/2601.08584v1', 'full_reports_new': 1,
    'report_text_pages': 14, 'report_original_pages_viewed': 7,
    'report_figures': 6, 'report_tables': 5, 'report_algorithms': 2,
    'blog_original_images_viewed': 17, 'image_view_records_including_PDF_pages': 24,
    'full_extracted_web_texts': 7, 'web_visible_lines': 460,
    'HF_mapped_texts': 29, 'HF_mapped_lines': 2120, 'HF_unique_texts': 23,
    'HF_unique_lines': 2034, 'HF_content_aliases': 6, 'HF_revisions': hf_revisions,
    'metadata_scoped_records': 9, 'journal_records': 76, 'Datawhale_new_reading_credit': 0,
    'original_source_files': 63, 'derived_source_files': 38, 'source_records': 101,
    'source_snapshots_committed': False, 'finite_groups': 13, 'selected_numeric_cells': 452,
    'benchmark_comparisons': 14, 'boolean_attention_cells': 366080,
    'handwritten_SwiGLU_formula_calls': 3, 'full_neural_model_forwards': 0,
    'pretrained_weights_loaded': 0, 'upstream_code_executed': False,
    'training_steps': 0, 'GPU_calls': 0, 'distributed_communications': 0,
    'new_dependency_installs': 0, 'new_agents': 0, 'paid_cloud_usage': 0,
    'new_audio_listening': 0, 'new_dynamic_media_viewing': 0,
    'new_formal_pages': 0, 'new_Lab_files': 0, 'formal_content': 413, 'navigation': 7,
    'protected_doc_index_records': 420, 'protected_Lab_index_records': 67176,
    'old_Mistral_source_records': 122, 'early_formal_files': 35, 'Lab160_files_within_early_formal': 22,
    'old_spatial_formal_exact_files_excluding_catalog': 35, 'old_font_formal_files': 41,
    'current_420_item_catalog_unchanged': True,
    'new_build': False, 'new_preview': False, 'new_full_suite_test_run': False,
    'original_benchmarks_reproduced': False, 'Ministral3_adopted_code_read': False,
    'formal_integration': False, 'family_complete': False, 'public_release': False,
    'whole_goal_complete': False, 'prior_hydration_warning_open': True,
    'whole_book_performance_gate_complete': False, 'next': next_step,
}
manifest = {
    'date': '2026-10-28', 'parent_commit': BASE, 'primary_pages_and_report': main,
    'HF_metadata_and_texts': hf, 'blog_original_images': images, 'derived_files': derived,
    'aliases': counts['aliases'], 'duplicate_figure_mapping': counts['duplicate_figure_mapping'],
    'reading_summary': summary, 'journal': f'research/reading/{N}.jsonl',
    'source_snapshots_committed': False,
    'note': 'Acquisition unread flags are historical; journal states record actual scoped reading and viewing. Derived paths do not imply reading credit.',
}
save(D / 'reading-summary.json', summary)
save(R / f'research/manifests/{N}.json', manifest)
save(R / 'research/mistral-successors-primary-acceptance-v1.json', {
    'passed_bounded_primary_reading_and_arithmetic_acceptance': True, 'summary': summary,
    'reading': f'reading/{N}.md', 'manifest': f'manifests/{N}.json',
    'checks': f'{N}/finite-checks-v1.json', 'next': f'{N}/adoption-next.md',
    'formal_integration': False, 'family_complete': False, 'whole_goal_complete': False,
})
save(D / 'preservation-check.json', {
    'passed': True, 'indexes': start['indexes'], 'old_Mistral_sources': 122,
    'early_formal_files': 35, 'Lab160_files_within_early_formal': 22,
    'old_spatial_files_except_catalog': 35, 'old_font_formal_files': 41,
    'catalog_matches_early_formal_acceptance': catalog,
    'all_existing_tracked_work_unchanged_before_maintenance': True,
    'upstream_snapshots_tracked': False, 'ignored_weights_rehashed': False,
})

paragraphs = [
    '**最新续作定位（Mistral后续原文）**：2026-10-28，Goal active，父8951e45f。Ministral3 v1十四页全文、7原页覆盖6图5表2算法；四博客/三目录460行、17网页原图；八HF仓库29映射文本2120行，去重23份2034行，六别名不重计。共76条记录，新论文信用1、Datawhale0。',
    '**实际检查与保全**：13组有限检查通过，452数字格、14表内比较、366080布尔注意力单元与参数/KV账；3次手写SwiGLU公式，不是模型训练。保留NeMo头宽/FFN、Ministral2410两配置长度、博客/卡片四格与报告概括反例。101新来源、旧122源、早期35正式文件含Lab160的22份、空间35/字体41及现catalog、420MD/67176Lab索引保全；413正文+7导航不变。0完整模型/训练/GPU/安装/代理/云费/新试听/构建。',
    '**直接下一步**：' + next_step + ' 当前仅原文与有限算术验收，现代采用代码/正式接入待办；旧hydration/大chunk性能及最终公开门继续。详reading/mistral-successors-primary-v1.md与mistral-successors-primary-acceptance-v1.json。',
]
maintenance = []
for rel in ['HANDOFF.md', 'research/first-edition-remaining-20261021.md']:
    oldbytes = (D / 'before' / rel).read_bytes()
    at = oldbytes.index(b'\n') + 1
    addition = ('\n' + '\n\n'.join('> ' + x for x in paragraphs) + '\n\n').encode()
    newbytes = oldbytes[:at] + addition + oldbytes[at:]
    (R / rel).write_bytes(newbytes)
    assert (R / rel).read_bytes() == newbytes
    maintenance.append({'file': rec(R / rel), 'all_old_bytes_preserved': True})
rel = 'research/implementation-log.md'
oldbytes = (D / 'before' / rel).read_bytes()
(R / rel).write_bytes(oldbytes + ('\n\n## 2026-10-28：Mistral后续原文与有限算术核读\n\n' + '\n'.join('- ' + x for x in paragraphs) + '\n').encode())
assert (R / rel).read_bytes().startswith(oldbytes)
maintenance.append({'file': rec(R / rel), 'all_old_bytes_preserved': True})

rel = 'research/model-source-inbox.json'
text = (D / 'before' / rel).read_bytes().decode()
obj = json.loads(text)
family = next(x for x in obj['families'] if x['family'] == 'Mistral/Ministral')
before = copy.deepcopy(family)
family.update(state=state, last_checked='2026-10-28', next=next_step)
updates = {
    '7B后续版本与Mixtral8x22B': 'release_and_pinned_cards_configs_read_bounded_checks_done_formal_pending',
    'NeMo、Ministral2410与Ministral3': state,
}
for entry in family['entries']:
    if entry['name'] in updates:
        entry.update(state=updates[entry['name']], next=next_step)
family['reading_records'] += [f'reading/{N}.md', f'reading/{N}.jsonl']
key = 'successors_primary_checkpoint'
assert key not in family
family[key] = {
    'manifest': f'manifests/{N}.json', 'acceptance': 'mistral-successors-primary-acceptance-v1.json',
    'full_reports_new': 1, 'report_text_pages': 14, 'original_report_pages': 7,
    'blog_images': 17, 'HF_unique_texts': 23, 'HF_unique_lines': 2034,
    'web_visible_lines': 460, 'finite_groups': 13, 'journal_records': 76,
    'Ministral3_adopted_code_read': False, 'formal_integration': False,
    'family_complete': False, 'public_release': False,
}
pos = text.index('"family": "Mistral/Ministral"')
a = text.rfind('{', 0, pos)
decoded, length = json.JSONDecoder().raw_decode(text[a:])
assert decoded == before
block = text[a:a + length]
nl = '\r\n' if '\r\n' in block else '\n'
prefix = text[text.rfind('\n', 0, a) + 1:a]
lines = json.dumps(family, ensure_ascii=False, indent=2).splitlines()
replacement = lines[0] + nl + nl.join(prefix + line for line in lines[1:])
new = text[:a] + replacement + text[a + length:]
assert json.loads(new) == obj
assert new[:a] == text[:a] and new[a + len(replacement):] == text[a + length:]
restored = copy.deepcopy(family)
for k in ['state', 'last_checked', 'next', 'reading_records']:
    restored[k] = before[k]
del restored[key]
for entry in restored['entries']:
    if entry['name'] in updates:
        previous = next(x for x in before['entries'] if x['name'] == entry['name'])
        for k in ['state', 'next']:
            entry[k] = previous[k]
assert restored == before
(R / rel).write_bytes(new.encode())
maintenance.append({'file': rec(R / rel), 'bytes_outside_Mistral_preserved': True,
                    'other_entries_and_previous_checkpoints_preserved': True})
save(D / 'maintenance-check.json', {'passed': True, 'files': maintenance})
assert set(git('diff', 'HEAD', '--name-only').decode().splitlines()) == set(start['before_files'])
excluded = {'check-lock.json', 'seal-v1.log', 'seal-v1.status.json',
            'stage-v1.log', 'stage-v1.status.json', 'staged-whitespace.log', 'staging-check.json'}
locked = [p for p in sorted(D.rglob('*')) if p.is_file() and p.name not in excluded]
locked += [R / rel for rel in start['before_files']]
locked += [R / f'research/reading/{N}.{ext}' for ext in ['md', 'jsonl']]
locked += [R / f'research/manifests/{N}.json', R / 'research/mistral-successors-primary-acceptance-v1.json']
save(D / 'check-lock.json', {'parent_commit': BASE, 'files': [rec(p) for p in locked],
                           'note': 'Seal/staging receipts excluded; all original snapshots remain ignored.'})
print(json.dumps({'passed': True, 'source_records': 101, 'journal_records': 76,
                  'finite_groups': 13, 'locked_files': len(locked), 'whole_goal_complete': False}))
