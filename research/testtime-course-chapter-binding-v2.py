"""Bind prose-only final edits to executed snippets and frozen result table; no replay."""
import hashlib
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
CHAPTER = ROOT / 'research/reading/testtime-course-1110.md'
OUT = ROOT / 'research/reading/testtime-course-chapter-binding-v2.json'
EXECUTION = ROOT / 'research/reading/testtime-course-chapter-check-v2.json'


def row(p):
    b = p.read_bytes()
    return {'path': p.relative_to(ROOT).as_posix(), 'bytes': len(b), 'sha256': hashlib.sha256(b).hexdigest()}


if OUT.exists():
    raise FileExistsError(OUT)
text = CHAPTER.read_text(encoding='utf-8')
executed = json.loads(EXECUTION.read_text(encoding='utf-8'))
blocks = re.findall(r'```python\n(.*?)```', text, re.S)
hashes = [hashlib.sha256(b.encode()).hexdigest() for b in blocks]
if executed['status'] != 'passed' or hashes != executed['code_block_sha256']:
    raise ValueError('Executed code differs')
render = ROOT / 'research/reading/testtime-course-math-check-v6.json'
rendered = json.loads(render.read_text(encoding='utf-8'))
if rendered['chapter_sha256'] != row(CHAPTER)['sha256']:
    raise ValueError('Final rendering differs')
report = json.loads((ROOT / 'labs/64-test-time-selection/outputs/formal-v1/report.json').read_text(encoding='utf-8'))
from fractions import Fraction
for r in report['macro_by_k']:
    values = [r['coverage']] + [r['methods'][m] for m in ['plurality', 'max_outcome', 'weighted_outcome_sum', 'step_product']]
    expected = '| ' + ' | '.join([str(r['k'])] + [str(Fraction(v['n'], v['d'])) for v in values]) + ' |'
    if expected not in text:
        raise ValueError('Final table differs')
record = {'status': 'passed', 'chapter': row(CHAPTER), 'execution_record': row(EXECUTION),
          'render_record': row(render), 'code_blocks_match': hashes, 'macro_table_rows_match': 4,
          'model_runs': 0, 'snippet_execs': 0, 'lab_report_replays': 0,
          'scope': 'Final prose edits bound by unchanged Python block bytes; macro table checked from saved report. No snippet or Lab64 rerun.'}
OUT.write_text(json.dumps(record, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
print(json.dumps(record, ensure_ascii=False))
