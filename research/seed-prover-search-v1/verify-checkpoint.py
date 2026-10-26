"""Verify source identity, coverage boundaries, outputs, and preservation."""
from pathlib import Path
from urllib.parse import unquote
import ast
import hashlib
import json
import re
import subprocess

R = Path(__file__).resolve().parents[2]
D = Path(__file__).resolve().parent
N = D.name
BASE = '61681316a5289c03c26a52c8120022904d486e6d'

def read(rel):
    return json.loads((R / rel).read_bytes())

def check(rows):
    for x in rows:
        raw = (R / x['path']).read_bytes()
        assert hashlib.sha256(raw).hexdigest() == x['sha256'], x['path']
        if 'bytes' in x:
            assert len(raw) == x['bytes'], x['path']
        if 'git_blob_sha1' in x:
            assert hashlib.sha1(f'blob {len(raw)}\0'.encode() + raw).hexdigest() == x['git_blob_sha1']

manifest = read(f'research/manifests/{N}.json')
rows = manifest['primary_sources'] + manifest['derived_files']
check(rows)
assert len(rows) == len({x['path'] for x in rows}) == 206
assert len(manifest['primary_sources']) == 44 and len(manifest['derived_files']) == 162
cache = R / '.references' / N
assert {p.relative_to(R).as_posix() for p in cache.rglob('*') if p.is_file()} == {x['path'] for x in rows}
journal = [json.loads(x) for x in (D / 'reading-progress.jsonl').read_text('utf-8').splitlines()]
batches = []
for p in sorted(D.glob('reading-batch-*.json')):
    batches.extend(json.loads(p.read_bytes()))
assert journal == batches and len(journal) == len({x['id'] for x in journal}) == 104
assert (D / 'reading-progress.jsonl').read_bytes() == (R / f'research/reading/{N}.jsonl').read_bytes()
s = manifest['reading']
assert s == read(f'research/{N}/reading-summary.json')
assert s['unique_full_research_papers_added'] == 3 and s['new_Datawhale_credit'] == 0
assert [p['pages'] for p in s['papers']] == [12, 28, 34]
assert [len(p['original_pages']) for p in s['papers']] == [8, 18, 20]
assert sum(p['figures'] for p in s['papers']) == 21 and sum(p['tables'] for p in s['papers']) == 3
assert s['papers'][1]['figure_numbers'] == [1, 2, 3, 4, 5, 7, 8, 9]
for p in s['papers']:
    read_rows = [x for x in journal if x['source'] == p['name'] + '.pdf']
    assert {x['page'] for x in read_rows} == set(range(1, p['pages'] + 1))
    assert {x['page'] for x in read_rows if 'original' in x['status']} == set(p['original_pages'])
    assert (cache / f'papers/{p["name"]}.pdf').is_file()
assert len(s['BFS2_selected_files_full_read']) == 21 and len(s['BFS2_selected_duplicate_initializers']) == 2
assert s['isolated_upstream_functions_executed'] == ['parse_have']
assert s['Lean_compilations'] == s['upstream_pipeline_runs'] == s['model_calls'] == 0
assert not s['BFS2_full_benchmark_data_read'] and not s['Delta_agent_implementation_read']
assert s['BFS2_commit'] == read(f'.references/{N}/code/bfs2/head.json')['sha']
assert s['HF_revision'] == read(f'.references/{N}/models/bfs1/metadata.json')['sha']
for duplicate in s['duplicates']:
    assert (R / duplicate['path']).read_bytes() == (R / duplicate['same_as']).read_bytes()

e = read(f'research/{N}/mechanisms-v2.json')
assert e['status'] == 'passed' and e['groups'] == len(e['results']) == 11
v = e['results']
assert v['demo_input_reconciliation']['tasks'] == 7 and v['demo_input_reconciliation']['plan_entries'] == 60
assert v['demo_input_reconciliation']['split_mismatch'] == ['amc12a_2008_p25']
assert v['delta_literal_pseudocode']['all_failure_traces'][1]['generations'] == 9
assert v['delta_literal_pseudocode']['all_failure_traces'][1]['verifications'] == 6
assert v['exact_math_examples']['tan5_ratio'] == '83'
assert v['exact_math_examples']['telescoping_product_5_to_124'] == '41/21'
assert v['budget_estimands']['bfs1_candidate_bound'] == 2457600
assert v['budget_estimands']['total_calls'] == 132
assert v['isolated_upstream_parser']['cases']['inner_assignment']['output'] == ['have h : (let n']
assert v['validation_and_cache_contracts']['status_proved'] == 2
assert v['validation_and_cache_contracts']['final_replay_passed'] == 1
lock = read(f'research/{N}/mechanism-lock.json')
check([lock['script']] + lock['results'])

allowed = {'HANDOFF.md', 'research/first-edition-remaining-20261021.md',
           'research/implementation-log.md', 'research/model-source-inbox.json'}
changed = set(subprocess.check_output(['git', 'diff', '--name-only', BASE], cwd=R, text=True).splitlines())
assert changed == allowed, changed
for rel in ['HANDOFF.md', 'research/first-edition-remaining-20261021.md']:
    old = (D / 'before' / rel).read_bytes()
    new = (R / rel).read_bytes()
    at = old.index(b'\n') + 1
    assert new.startswith(old[:at]) and new.endswith(old[at:])
assert (R / 'research/implementation-log.md').read_bytes().startswith((D / 'before/research/implementation-log.md').read_bytes())

def split_seed(raw):
    text = raw.decode('utf-8')
    pos = text.index('"family": "Seed"')
    start = text.rfind('{', 0, pos)
    obj, length = json.JSONDecoder().raw_decode(text[start:])
    return text[:start], obj, text[start + length:]

oldpre, oldseed, oldsuf = split_seed((D / 'before/research/model-source-inbox.json').read_bytes())
newpre, newseed, newsuf = split_seed((R / 'research/model-source-inbox.json').read_bytes())
assert oldpre == newpre and oldsuf == newsuf
for entry in oldseed['entries']:
    if entry['name'] != 'Seed-Prover与形式化数学':
        assert next(x for x in newseed['entries'] if x['name'] == entry['name']) == entry
for key in oldseed:
    if key not in {'entries', 'state', 'next', 'reading_records'}:
        assert newseed[key] == oldseed[key], key
assert newseed['reading_records'][:-2] == oldseed['reading_records']
assert newseed['seed_prover_search_reading_checkpoint']['new_full_paper_credit'] == 3
assert not subprocess.check_output(['git', 'ls-files', '.references'], cwd=R).strip()
assert len(list((R / 'docs/zh-cn').rglob('*.md'))) == 390
prior = read('research/manifests/seed-prover-primary-v1.json')
check(prior['primary_sources'] + prior['derived_files'])
assert len(prior['primary_sources'] + prior['derived_files']) == 143

links = 0
for p in [R / f'research/reading/{N}.md', D / 'adoption-next.md',
          D / 'experiment-design-addendum.md', D / 'THIRD_PARTY_NOTICES.md']:
    text = p.read_text('utf-8')
    assert '\ufffd' not in text
    for target in re.findall(r'\]\(([^)]+)\)', text):
        if target.startswith(('http:', 'https:', '#')):
            continue
        assert (p.parent / unquote(target.split('#')[0])).is_file(), (p, target)
        links += 1
assert len(re.findall(r'^## ', (D / 'experiment-design-addendum.md').read_text('utf-8'), re.M)) == 6
for p in D.glob('*.py'):
    ast.parse(p.read_text('utf-8'), filename=str(p))
for label in ['acquire-v1', 'papers-v1', 'code-index-v1', 'selected-code-v1', 'mechanisms-v2', 'seal-v1']:
    assert read(f'research/{N}/{label}.status.json')['exit_code'] == 0, label
assert read(f'research/{N}/mechanisms-v1.status.json')['exit_code'] == 1
assert 'assert trig_ratio == 83' in (D / 'mechanisms-v1.log').read_text('utf-8')
acceptance = read('research/seed-prover-search-acceptance-v1.json')
assert acceptance['reading'] == s and not acceptance['whole_goal_complete'] and not acceptance['public_release']
out = {'status': 'passed', 'source_and_derived_hashes': 206, 'primary': 44, 'derived': 162,
       'journal_records': 104, 'new_full_paper_credit': 3, 'paper_pages': 74,
       'original_pages_viewed': 46, 'numbered_figures': 21, 'tables': 3, 'algorithms': 3,
       'mechanism_groups': 11, 'selected_BFS2_full_text_files': 21, 'duplicate_initializers': 2,
       'formal_markdown_files': 390, 'formal_content': 383, 'navigation': 7, 'local_links': links,
       'design_addendum_sections': 6, 'prior_docs_and_labs_unchanged': True,
       'maintenance_history_bytes_preserved': True, 'non_Seed_inbox_bytes_preserved': True,
       'old_Seed_entries_and_checkpoints_preserved_except_Prover_progress': True,
       'prior_source_records_rehashed': 143, 'Lean_compilations': 0, 'model_calls': 0,
       'upstream_pipeline_runs': 0, 'isolated_upstream_functions_executed': 1,
       'site_rebuild': False, 'public_release': False, 'whole_goal_complete': False,
       'initial_own_fixture_failure_preserved': True, 'expected_tracked_changes': sorted(changed)}
with (D / 'verification-v1.json').open('x', encoding='utf-8', newline='\n') as f:
    json.dump(out, f, ensure_ascii=False, indent=2)
    f.write('\n')
print(json.dumps(out, ensure_ascii=False, indent=2))
