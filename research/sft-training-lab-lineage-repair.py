"""Preserve v2 pre-provenance bytes; record a post-result metadata repair honestly."""
from pathlib import Path
import hashlib
import json
import shutil
import sys
ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT / 'labs/54-small-sft'
sys.path.insert(0, str(LAB))
import train as lab
def read(path): return json.loads(path.read_text(encoding='utf-8'))
def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def write(path,value):
    path.write_text(json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8',newline='\n')
v1, v2 = LAB/'outputs/comparison-v1', LAB/'outputs/comparison-v2'
before = ROOT/'research/reading/sft-training-lab-before-v2-provenance'
before.mkdir(exist_ok=False)
for name in ['selection-before-heldout.json','report.json','sha256.json']:
    shutil.copyfile(v2/name,before/name)
r1,r2 = read(v1/'report.json'),read(v2/'report.json')
assert {k:v for k,v in r1.items() if k != 'selection_file_sha256'} == {k:v for k,v in r2.items() if k != 'selection_file_sha256'}
changed = []
for name in ['shared_expanded_step0','selected_full_sequence','selected_assistant_only']:
    a,b = lab.load_pt(v1/(name+'.pt')),lab.load_pt(v2/(name+'.pt'))
    assert lab.old.equal_state({k:v for k,v in a.items() if k!='lineage'}, {k:v for k,v in b.items() if k!='lineage'})
    branch = 'assistant_only' if name=='selected_assistant_only' else 'full_sequence'
    assert b['lineage'] == r2['source_identities'][branch]
    if a['lineage'] != b['lineage']:
        changed.append({'model':name,'old_lineage_branch':a['lineage']['branch'],'new_lineage_branch':b['lineage']['branch']})
assert len(changed)==1 and changed[0]['model']=='selected_assistant_only'
history = {'first_preheldout_selection': {'path':'labs/54-small-sft/outputs/comparison-v1/selection-before-heldout.json', 'sha256':sha(v1/'selection-before-heldout.json')},
           'first_comparison_report_sha256':sha(v1/'report.json'),
           'first_reporting_source_archive':'research/reading/sft-training-lab-before-lineage-fix/reports.py',
           'first_reporting_source_sha256':sha(ROOT/'research/reading/sft-training-lab-before-lineage-fix/reports.py'),
           'repair':'Only assistant inference lineage corrected. v2 finalize was rerun after v1 results were known; same fixed weights, all metrics and all180 trajectories exactly equal; no training, setting change, or new model selection.',
           'v2_is_first_blind_heldout':False, 'all_numerical_report_fields_and_180_trajectories_equal':True}
selection = read(v2/'selection-before-heldout.json')
selection['evaluation_history'] = history
write(v2/'selection-before-heldout.json', selection)
r2['selection_file_sha256'] = sha(v2/'selection-before-heldout.json')
r2['evaluation_history'] = history
write(v2/'report.json',r2)
write(v2/'sha256.json',{path.name:sha(path) for path in sorted(v2.iterdir()) if path.is_file() and path.name!='sha256.json'})
record = {'schema':'lab54-lineage-repair-v1','actual_changes':changed,'history':history,
          'original_v2_metadata_archive':{str(path.relative_to(ROOT)):sha(path) for path in sorted(before.iterdir())},
          'v1_report_sha256':sha(v1/'report.json'),'v2_report_sha256':sha(v2/'report.json'),
          'v1_to_v2_report_differences':['selection_file_sha256','evaluation_history'],
          'all_model_tensors_and_other_inference_fields_equal':True}
destination = ROOT/'research/reading/sft-training-lab-lineage-repair.json'
assert not destination.exists()
write(destination,record)
print(json.dumps(record,ensure_ascii=False))
