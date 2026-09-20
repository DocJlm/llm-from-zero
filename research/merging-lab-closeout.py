"""Freeze the completed chapter and Lab without rescoring any candidate."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
READING = ROOT / 'research/reading'
FREEZE = READING / 'merging-lab-freeze.json'
DEPS = [READING / f'merging-lab-{name}.json' for name in (
    'design-freeze', 'independent-core-freeze', 'independent-freeze', 'independent-chapter-freeze')]


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def identity(path):
    return {'path':path.relative_to(ROOT).as_posix(), 'sha256':digest(path), 'bytes':path.stat().st_size}


def write_new(path, payload):
    with path.open('x', encoding='utf-8') as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
        f.write('\n')


def supplement():
    entries = []
    for ext in ('txt', 'png'):
        path = ROOT / f'.references/merging-primary/task-arithmetic-v3/page-005.{ext}'
        entries.append({**identity(path), 'actual_scope':'Full selected physical page, not new whole-paper reading',
                        'observation':'Fig2/3 and text: 98.9% is average normalized accuracy for pairs of image-classification task vectors; denominator is respective separately finetuned accuracy. Added exact page link; noted Fig3 different subset aggregation.'})
    payload = {
        'status':'completed_chapter_and_lab_evidence_supplement', 'date':'2026-09-20',
        'design_source_use':identity(READING / 'merging-lab-source-use.json'),
        'new_original_pages':1, 'entries':entries,
        'actual_author_scope':'Authored/read all six Lab Python files, README and full chapter; read formal run plan/execution and all three independent handoff/review records. Full saved rows were programmatically checked, not manually read line by line.',
        'inherited_scope':'Original design used eleven full research notes and four selected original TXT/PNG pages. Earlier self-completed full-paper/mergekit work retains its old ledger. Other researchers readings are not relabelled as this authors new whole-paper reading.',
        'revision':'Accepted five independent editorial changes: exact 98.9% page link, L1 definition, normalization denominator, explicit unit LoRA scales in body and exercise 6. No algorithm or numeric input/result changed.',
        'limits':['No model training, downloaded weights, upstream mergekit execution, API/GPU use.',
                  'No full site build, browser/mobile acceptance, git commit/push or deployment in this subtask.']
    }
    write_new(READING / 'merging-lab-source-use-supplement.json', payload)


def verify_entries(record):
    count = 0
    for key in ('artifacts', 'sources'):
        for entry in record.get(key, []):
            p = ROOT / entry['path']
            assert digest(p) == entry['sha256'], entry['path']
            if 'bytes' in entry:
                assert p.stat().st_size == entry['bytes'], entry['path']
            count += 1
    return count


def verify():
    payload = json.loads(FREEZE.read_text(encoding='utf-8'))
    direct = verify_entries(payload)
    dep_counts = {}
    for dep in DEPS:
        dep_counts[dep.name] = verify_entries(json.loads(dep.read_text(encoding='utf-8')))
    print(json.dumps({'status':'completed_package_freeze_verified', 'artifacts':len(payload['artifacts']),
                      'sources':len(payload['sources']), 'direct_identities':direct,
                      'dependency_listed_identities':dep_counts, 'freeze_sha256':digest(FREEZE)}))


def freeze():
    if FREEZE.exists():
        raise FileExistsError(FREEZE)
    files = sorted(p for p in (ROOT / 'labs/57-model-merging').rglob('*') if p.is_file() and '__pycache__' not in p.parts)
    files.append(READING / 'merging-drafts/combining-adapted-models.md')
    files += [ROOT / f'research/merging-lab-{name}' for name in
              ('formal-run.py', 'chapter-static.mjs', 'chapter-check.py', 'closeout.py')]
    files += [READING / f'merging-lab-{name}' for name in
              ('formal-run-plan.json', 'formal-run-execution.json', 'chapter-static.json',
               'chapter-check.json', 'author-review.md', 'handoff.md', 'source-use-supplement.json')]
    sources = DEPS + [ROOT / f'.references/merging-primary/task-arithmetic-v3/page-005.{ext}' for ext in ('txt', 'png')]
    sources += [ROOT / 'docs/.vitepress/math-output.mjs', ROOT / 'package-lock.json']
    chapter_hash = digest(READING / 'merging-drafts/combining-adapted-models.md')
    for result in ('chapter-static.json', 'chapter-check.json'):
        check = json.loads((READING / f'merging-lab-{result}').read_text(encoding='utf-8'))
        assert check['status'] == 'passed' and check['chapter_sha256'] == chapter_hash
    for dep in DEPS:
        verify_entries(json.loads(dep.read_text(encoding='utf-8')))
    write_new(FREEZE, {
        'schema':'lab57-completed-chapter-freeze-v1', 'status':'completed_candidate_and_lab_awaiting_root_site_integration',
        'date':'2026-09-20', 'artifacts':[identity(p) for p in files], 'sources':[identity(p) for p in sources],
        'scope':'1009 full chapter and fixed synthetic 9-parameter Lab57; independent review dependencies stay frozen. Not actual LLM training/quality/deployment evidence.'})
    verify()


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('action', choices=('supplement', 'freeze', 'verify'))
    args = parser.parse_args()
    {'supplement':supplement, 'freeze':freeze, 'verify':verify}[args.action]()
