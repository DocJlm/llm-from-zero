"""Rebuild this group's mechanical inventory. This never claims a source was read."""
from collections import Counter, defaultdict
from pathlib import Path
import json

ROOT = Path(__file__).resolve().parents[2]
REPOS = ['happy-llm', 'so-large-lm', 'llm-preview', 'base-llm',
         'llms-from-scratch-cn', 'tiny-universe', 'code-your-own-llm',
         'diy-llm', 'llm-algo-leetcode', 'post-training-of-llms']
TEXT = {'.md', '.mdx', '.ipynb', '.rst', '.qmd', '.py'}
METADATA = {'AGENTS.md', 'CODE_OF_CONDUCT.md', 'CONTRIBUTING.md', 'LICENSE.md',
            'CHANGELOG.md', '_sidebar.md'}
records = []
for repo in REPOS:
    m = json.loads((ROOT/'research/manifests'/f'datawhalechina--{repo}.json').read_text(encoding='utf-8'))
    for item in m['files']:
        p = Path(item['path'])
        is_course_config = repo == 'base-llm' and item['path'].startswith('code/C20/seeker-omni/') and p.suffix.lower() in {'.yaml', '.toml'}
        is_course_config = is_course_config or (repo == 'tiny-universe' and item['path'].startswith('content/TinyEval/') and item['download_state'] == 'downloaded' and (p.suffix.lower() in {'.json', '.jsonl'} or p.name == 'requirements.txt'))
        is_course_config = is_course_config or (repo == 'diy-llm' and item['path'].startswith('coursework/assignment5-alignment/') and (p.suffix == '.prompt' or p.name == 'pyproject.toml'))
        if p.suffix.lower() not in TEXT | {'.pdf'} and not is_course_config:
            continue
        if item['bytes'] == 0:
            category = 'empty_file'
        elif p.suffix == '.pdf':
            category = 'pdf_to_review' if item['download_state'] == 'downloaded' else 'pdf_not_downloaded'
        elif p.name in METADATA:
            category = 'metadata_candidate'
        elif len(p.parts) == 1 and p.name.lower().startswith('readme'):
            category = 'repository_index_candidate'
        elif is_course_config:
            category = 'experiment_config_to_review'
        elif p.suffix == '.py':
            category = 'code_to_review'
        else:
            category = 'tutorial_candidate'
        record = {'repository':m['repository'], 'commit':m['commit'],
                  'path': item['path'], 'bytes':item['bytes'], 'blob_sha':item['blob_sha'],
                  'download_state':item['download_state'], 'inventory_category':category,
                  'reading_state':'unread', 'classification_basis':'path/extension/size; not full-text review'}
        if p.suffix == '.ipynb' and item['download_state'] == 'downloaded':
            nb = json.loads((ROOT/'.references'/m['repository']/item['path']).read_text(encoding='utf-8-sig'))
            record['cells'] = dict(Counter(c['cell_type'] for c in nb.get('cells',[])))
            record['text_characters'] = sum(len(''.join(c.get('source',[]))) for c in nb.get('cells',[]))
        records.append(record)

# Exact identity is mechanical evidence, not proof that the canonical text was read.
seen = {}
for r in records:
    if r['bytes'] == 0:
        continue
    key = (r['blob_sha'], r['bytes'])
    if key in seen:
        r['exact_duplicate_of'] = seen[key]
    else:
        seen[key] = {'repository':r['repository'], 'path':r['path']}

read_records = []
for reading_file in sorted((ROOT/'research/reading').glob('language-batch*.jsonl')):
    read_records.extend(json.loads(s) for s in reading_file.read_text(encoding='utf-8').splitlines() if s.strip())
read_map = {(r['repository'],r['path']):r for r in read_records}

# Record likely site mirrors separately. A matching path is NOT evidence of exact identity.
by_path = {(r['repository'], r['path']):r for r in records}
for r in records:
    if r['repository'].endswith('/llm-algo-leetcode') and r['path'].startswith('docs/'):
        other = by_path.get((r['repository'],r['path'][5:]))
        if other:
            r['site_mirror_candidate_of'] = other['path']
            r['site_mirror_exact'] = r['blob_sha'] == other['blob_sha']
for r in records:
    note = read_map.get((r['repository'],r['path']))
    if note:
        r['reading_state'] = note['status']

out = ROOT/'research/reading'
(out/'language-inventory.json').write_text(json.dumps({
    'generated_date':'2026-09-19',
    'warning':'Inventory classifications are provisional; only reading JSONL establishes actual reading.',
    'files':records}, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
queue = [r for r in records if r['reading_state'] in {'unread','partial'} and r['inventory_category'] not in {'empty_file','metadata_candidate','repository_index_candidate'}]
(out/'language-remaining-queue.json').write_text(json.dumps({
    'warning':'Queue includes exact duplicates pending canonical reading; do not count them twice. PDF extraction and near-duplicate verification remain.',
    'priority':'Finish translated fundamentals and paired solutions; happy-llm core; base-llm; so-large-lm; llm-preview; tiny-universe; code-your-own-llm; diy-llm; llm-algo-leetcode; post-training-of-llms.',
    'files':queue},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
for repo in REPOS:
    rr = [r for r in records if r['repository'].endswith('/'+repo)]
    print(json.dumps({'repository':repo,'text_and_pdf':len(rr),
          'categories':dict(Counter(r['inventory_category'] for r in rr)),
          'exact_duplicates':sum('exact_duplicate_of' in r for r in rr),
          'site_mirror_candidates':sum('site_mirror_candidate_of' in r for r in rr),
          'recorded_reading':dict(Counter(r['reading_state'] for r in rr))},ensure_ascii=False))
