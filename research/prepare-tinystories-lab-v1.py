"""Copy factual fields, not upstream source text, into the authored companion."""
import hashlib
import json
from pathlib import Path

root = Path(__file__).resolve().parents[1]
target = root / 'labs/125-tinystories-audit'
target.mkdir(exist_ok=False)
report_path = root / 'research/tinystories-intake-v1/metadata-arithmetic-v1/report.json'
report = json.loads(report_path.read_text(encoding='utf-8'))
rows = []
for row in report['rows']:
    fields = ['repository', 'revision', 'config_sha256', 'hidden_size', 'layers',
              'heads', 'vocabulary', 'position_slots', 'local_window',
              'attention_layers', 'declared_weight_file']
    fact = {key: row[key] for key in fields}
    base = 'https://huggingface.co/' + row['repository']
    fact['config_url'] = base + '/blob/' + row['revision'] + '/config.json'
    fact['weight_metadata_scope'] = 'publisher API declaration; no weight downloaded'
    rows.append(fact)
facts = {
    'schema': 'tinystories-facts-v1', 'checked_date': '2026-10-21',
    'derivation': 'Selected factual fields transcribed from pinned config and publisher metadata; no upstream files or weights redistributed.',
    'source_audit': report_path.relative_to(root).as_posix(),
    'source_audit_sha256': hashlib.sha256(report_path.read_bytes()).hexdigest(),
    'assumptions': {'mlp_multiplier': 4, 'tied_output_head': True,
                    'qkv_bias': False, 'attention_output_bias': True,
                    'mlp_bias': True, 'layer_norm_affine': True,
                    'implementation': 'Transformers 4.28.0/4.28.1 GPT-Neo selected constructor ranges'},
    'models': rows,
}
(target / 'facts-v1.json').write_text(json.dumps(facts, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
print(json.dumps({'models': len(rows), 'path': str(target), 'weights_copied': 0}))
