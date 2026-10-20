"""Freeze existing evidence for the reporting lesson; never rerun a model."""
import hashlib
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT / 'labs/124-research-reporting'
INTAKE = ROOT / 'research/research-reporting-intake-v1'
SOURCES = {
    'small_material': 'research/small-lm-project-public-intake-v1/study-material.json',
    'capability': 'labs/122-capability-project/results/generation-stage-v1/scored/report.json',
    'evidence': 'labs/123-assistant-research/results/evidence-measurement-v1/summary.json',
    'questions': 'labs/123-assistant-research/results/evidence-measurement-v1/per-question.jsonl',
    'resources': 'labs/123-assistant-research/results/resource-design-v2/report.json',
    'assistant_study': 'labs/123-assistant-research/study-v1.json',
    'small_report': 'labs/121-small-lm-project/PROJECT-REPORT-v1.md',
    'capability_report': 'labs/122-capability-project/PROJECT-REPORT-v1.md',
    'assistant_report': 'labs/123-assistant-research/RESEARCH-REPORT-V1.md',
}

if __name__ == '__main__':
    target = LAB / 'evidence-v1'
    if target.exists() or INTAKE.exists():
        raise SystemExit('Refuse to replace an existing evidence/intake directory')
    target.mkdir(parents=True)
    INTAKE.mkdir()
    head = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip()
    rows = []
    for key, original in SOURCES.items():
        data = (ROOT / original).read_bytes()
        name = key + Path(original).suffix
        (target / name).write_bytes(data)
        rows.append({'id': key, 'path': 'evidence-v1/' + name, 'original': original,
                     'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest()})
    lock = {'schema': 'lab124-source-lock-v1', 'parent_commit': head, 'date': '2026-10-21',
            'scope': 'byte-identical existing project records; not raw-model replay or external review',
            'files': rows}
    (LAB / 'source-lock-v1.json').write_text(json.dumps(lock, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    for name in ['HANDOFF.md', 'research/curriculum-independent-research.md', 'research/implementation-log.md']:
        (INTAKE / ('before-' + Path(name).name)).write_bytes((ROOT / name).read_bytes())
    (INTAKE / Path(__file__).name).write_bytes(Path(__file__).read_bytes())
    print(json.dumps({'source_files': len(rows), 'source_bytes': sum(r['bytes'] for r in rows), 'parent': head}))
