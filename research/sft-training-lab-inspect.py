"""Read frozen run outputs; no training or selection changes."""
import json
import hashlib
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT / 'labs/54-small-sft'
def read(path): return json.loads(path.read_text(encoding='utf-8'))
report = read(LAB / 'outputs/comparison-v1/report.json')
out = {'selection': read(LAB / 'outputs/comparison-v1/selection-before-heldout.json'),
       'budget': report['training_budget'], 'coverage': report['coverage'],
       'baselines': report['common_assistant_baselines'], 'old_probe': report['old_domain_probe'],
       'new_metrics': {}, 'learning_curves': {}, 'test_all_outputs': {}, 'first_train': {}}
for name, splits in report['new_task'].items():
    out['new_metrics'][name] = {split: {'nll': item['assistant_NLL'],
        'generation': {k:v for k,v in item['generation'].items() if k != 'records'}} for split,item in splits.items()}
    out['test_all_outputs'][name] = [{k:r[k] for k in ('conversation','message_index','reference_original_string', 'decoded_content','new_token_ids','stop_reason','invalid_protocol_or_UNK_content')} for r in splits['test']['generation']['records']]
    out['first_train'][name] = splits['train']['generation']['records'][:3]
for branch, directory in [('full_sequence','full-v1'),('assistant_only','assistant-v1')]:
    record = read(LAB / 'outputs' / directory / 'report.json')
    out['learning_curves'][branch] = record['evaluations_common_assistant']
    out.setdefault('first_batches', {})[branch] = record['history'][:1]
out['source_hashes'] = {str(path.relative_to(ROOT)): hashlib.sha256(path.read_bytes()).hexdigest()
    for path in sorted(LAB.rglob('*')) if path.is_file()}
destination = ROOT / 'research/reading/sft-training-lab-inspection.json'
with destination.open('x',encoding='utf-8',newline='\n') as stream:
    json.dump(out,stream,ensure_ascii=False,indent=2); stream.write('\n')
print(json.dumps({key:out[key] for key in ('new_metrics','test_all_outputs','baselines','first_batches')},ensure_ascii=False,indent=2))
