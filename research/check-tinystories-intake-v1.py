"""Bounded author verification, not an independent review or model experiment."""
import copy
import hashlib
import importlib.util
import json
import math
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/'research/tinystories-intake-v1/cpu-verification-v1'
OUT.mkdir(exist_ok=False)
(OUT/Path(__file__).name).write_bytes(Path(__file__).read_bytes())
read = lambda p: json.loads(p.read_text(encoding='utf-8'))
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()

verified_sources = []
def visit(value):
    if isinstance(value, dict):
        if 'path' in value and 'sha256' in value:
            path = ROOT/value['path']
            assert sha(path) == value['sha256'], path
            if 'bytes' in value:
                assert path.stat().st_size == value['bytes'], path
            verified_sources.append(value['path'])
        for child in value.values():
            visit(child)
    elif isinstance(value, list):
        for child in value:
            visit(child)

manifests = [ROOT/'research/manifests'/name for name in
             ['tinystories-paper-v2.json', 'tinystories-model-metadata-v1.json', 'tinystories-implementation-v1.json']]
for manifest in manifests:
    visit(read(manifest))
paper = read(manifests[0])
assert len(paper['pages']) == 27
assert sum(p['image']['actually_viewed'] for p in paper['pages']) == 18
paper_notes = [json.loads(line) for line in (ROOT/'research/reading/tinystories-paper-v2-pages.jsonl').read_text(encoding='utf-8').splitlines()]
assert [row['page'] for row in paper_notes] == list(range(1, 28))
assert all(row['knowledge_points'] and row['status']=='full_text_read' for row in paper_notes)
metadata = read(manifests[1])
assert metadata['actual_reading']['configs'] == 14
assert metadata['actual_reading']['README_files'] == 3
assert metadata['actual_reading']['README_404'] == 11

lab = ROOT/'labs/125-tinystories-audit'
facts = read(lab/'facts-v1.json')
examples = read(lab/'examples-v1.json')
actual = read(lab/'results/cpu-v1/report.json')
source = read(ROOT/'research/tinystories-intake-v1/metadata-arithmetic-v1/report.json')
assert sha(ROOT/facts['source_audit']) == facts['source_audit_sha256']
counts = {r['repository']: r['configured_parameter_count'] for r in source['rows']}
assert len(counts)==14
assert {r['repository']: r['total_unique_parameters'] for r in actual['models']} == counts
assert actual['declared_unique_weight_hashes']==12 and len(actual['declared_aliases'])==2
assert actual['overlap']['membership_precision']['exact']=='2/3'
assert actual['overlap']['clipped_precision']['exact']=='1/3'
assert actual['normalization']['old_endpoint']['exact']=='4/5'
assert actual['normalization']['new_endpoint']['exact']=='4/7'
assert actual['greedy']['greedy_probability']['exact']=='3/10'
assert actual['greedy']['joint_best_probability']['exact']=='9/25'
assert actual['balanced_scores']['observed_output_weighted_mean']['exact']=='6'
assert actual['balanced_scores']['observed_prompt_weighted_mean']['exact']=='6'
assert actual['missing_scores']['observed_output_weighted_mean']['exact']=='33/5'
assert actual['missing_scores']['observed_prompt_weighted_mean']['exact']=='6'
assert actual['missing_scores']['missing_outputs']==1
for identity in actual['inputs']:
    assert sha(lab/identity['name']) == identity['sha256']

spec = importlib.util.spec_from_file_location('tinystories_audit', lab/'audit.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
assert module.overlap('one', 'one', 2)['clipped_precision'] is None
assert module.overlap('red boat', '', 2)['clipped_precision']['exact']=='0'
assert module.normalize(7,7,7) is None
assert module.score_groups([{'prompt_id':'no-output','scores':[None,None]}])['observed_prompt_weighted_mean'] is None

prompts = [json.loads(line) for line in (lab/'generation-prompts-v1.jsonl').read_text(encoding='utf-8').splitlines()]
assert len(prompts)==12 and len({p['id'] for p in prompts})==12
assert all(p['source']=='author_original' and p['outputs'] is None for p in prompts)
assert all(1+len(p['prompt'].encode('utf-8'))+128<=512 for p in prompts)
parameters = [259*d+512*d+n*(12*d*d+10*d)+2*d for d,n in [(64,8),(128,2)]]
assert parameters==[447808,494720]
assert [16*p for p in parameters]==[7164928,7915520]
assert 2*32*512==4*2*8*512==32768
assert 1024*32768==33554432
assert 2*3*12*4==288
lr = lambda u: 5e-4*u/32 if u<=32 else 1e-5+(5e-4-1e-5)/2*(1+math.cos(math.pi*(u-32)/(1024-32)))
assert math.isclose(lr(1),1.5625e-5) and math.isclose(lr(32),5e-4) and math.isclose(lr(1024),1e-5)

temporary_parent = Path(tempfile.gettempdir()).resolve()
temporary = Path(tempfile.mkdtemp(prefix='llm-tinystories-')).resolve()
assert temporary.is_relative_to(temporary_parent) and temporary!=temporary_parent
cli = []
try:
    copy_dir = temporary/'中文伴随实验'
    copy_dir.mkdir()
    for name in ['audit.py','facts-v1.json','examples-v1.json']:
        shutil.copyfile(lab/name, copy_dir/name)
    def run(label, extra, code):
        args = [sys.executable,'-X','utf8',str(copy_dir/'audit.py'),*extra]
        result = subprocess.run(args,cwd=temporary,text=True,encoding='utf-8',capture_output=True,timeout=30)
        cli.append({'label':label,'exit_code':result.returncode,'stdout':result.stdout,'stderr':result.stderr})
        assert result.returncode==code, cli[-1]
    run('outside_repository_success',['--out','outside-result'],0)
    outside_report = temporary/'outside-result/report.json'
    assert read(outside_report)==actual
    original_report_sha = sha(outside_report)
    run('existing_output_refused',['--out','outside-result'],2)
    assert sha(outside_report)==original_report_sha
    duplicate = temporary/'duplicate.json'
    duplicate.write_text('{"schema":1,"schema":2}',encoding='utf-8')
    run('duplicate_input_key_refused',['--examples',str(duplicate),'--out','duplicate-result'],1)
    assert not (temporary/'duplicate-result').exists()
    invalid = copy.deepcopy(examples)
    invalid['grouped_scores'][0]['scores'][0]=True
    boolean = temporary/'boolean-score.json'
    boolean.write_text(json.dumps(invalid),encoding='utf-8')
    run('boolean_score_refused',['--examples',str(boolean),'--out','boolean-result'],1)
    assert not (temporary/'boolean-result').exists()
    (OUT/'outside-report.json').write_bytes(outside_report.read_bytes())
finally:
    resolved = temporary.resolve()
    assert resolved==temporary and resolved.is_relative_to(temporary_parent) and resolved.name.startswith('llm-tinystories-')
    shutil.rmtree(resolved)

report = {'passed':True, 'scope':'same-author source identities, finite arithmetic and isolated CPU CLI; no external independent review',
          'source_identity_records':len(verified_sources),'unique_cached_files_checked':len(set(verified_sources)),
          'paper_page_notes':27,'original_figure_pages_marked_viewed':18,'configs':14,'readmes':3,'unavailable_readmes':11,
          'shape_audit_matches':14,'declared_hash_groups':12,'authored_prompts':12,
          'prompt_input_plus_max_new_tokens': [1+len(p['prompt'].encode('utf-8'))+128 for p in prompts],
          'boundary_cases':['no_ngram_denominator','empty_reference','equal_normalization_endpoints','all_missing_scores'],
          'cli_runs':cli,'outside_report_sha256':original_report_sha,'temporary_cleaned':not temporary.exists(),
          'planned_not_run':{'parameters':parameters,'targets_per_update':32768,'total_targets_per_run':33554432,'training_runs':6,'generated_samples':288},
          'model_calls':0,'training_updates':0,'gpu_runs':0,'new_independent_reviews':0}
(OUT/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps({k:v for k,v in report.items() if k!='cli_runs'},ensure_ascii=False))
