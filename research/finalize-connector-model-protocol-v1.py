"""Verify saved artifacts and protocol syntax/scope; do not rerun models."""
import ast
from collections import Counter
from datetime import datetime,timezone
import hashlib
import json
from pathlib import Path
import re

import numpy as np

ROOT=Path(__file__).resolve().parents[1]
LAB=ROOT/'labs/100-visual-language-connectors'
OUT=ROOT/'research/connector-model-protocol-acceptance-v1.json'
assert not OUT.exists()


def read(p):return json.loads(p.read_text('utf-8'))


def identity(p,base=ROOT):
    b=p.read_bytes()
    return dict(path=p.relative_to(base).as_posix(),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())


def verify(record,base=ROOT):
    actual=identity(base/record['path'],base)
    assert actual=={k:record[k] for k in ['path','bytes','sha256']},record['path']


manifest_counts={}
for folder in [LAB/'real-model-inputs',LAB/'results/real-inputs-v1',ROOT/'research/connector-tiny-model-v1']:
    manifest=read(folder/'manifest.json')
    for row in manifest['files']:verify(row,folder)
    manifest_counts[folder.relative_to(ROOT).as_posix()]=len(manifest['files'])
frozen=read(LAB/'input-freeze.json')
for row in frozen['files']:verify(row)
assert len(frozen['files'])==78
spec=read(LAB/'real-model-spec.json')
data=read(LAB/'real-model-inputs/dataset.json')
assert len(data['images'])==12 and len(data['examples'])==24 and len(data['diagnostics'])==4
assert Counter(e['split'] for e in data['examples'])==dict(train=16,validation=4,test=4)
groups={}
for image in data['images']:
    verify(image['source'])
    verify(image['identity'],LAB/'real-model-inputs')
    assert (ROOT/image['source']['path']).read_bytes()==(LAB/'real-model-inputs'/image['file']).read_bytes()
    groups.setdefault(image['source_group_id'],set()).add(image['split'])
assert len(groups)==6 and all(len(s)==1 for s in groups.values())
for item in spec['files']:
    if 'local_identity' in item:verify(item['local_identity'])
    else:
        assert item['provenance']=='remote_LFS_declaration_only_no_weight_download'
        assert not (ROOT/'.references/multimodal-connector/model-intake-v1/model'/item['name']).exists()
report=read(LAB/'results/real-inputs-v1/report.json')
assert report['record_count']==len(report['records'])==104
verify(report['model_spec'],LAB);verify(report['inputs'],LAB)
expected_modes=Counter({(geometry,mode):24 if mode else 28 for geometry in spec['geometry_policies'] for mode in [True,False]})
assert Counter((x['geometry'],x['training']) for x in report['records'])==expected_modes
for record in report['records']:
    tag=record['id']+('-train' if record['training'] else '-infer')
    folder=LAB/'results/real-inputs-v1'/record['geometry']
    actual=read(folder/(tag+'.json'))
    assert actual['input_ids'].count(32000)==576*len(actual['image_ids'])
    assert actual['input_length']==len(actual['input_ids'])
    assert actual['input_length']+actual['generation_reserve']<=4096
    if actual['training']:
        assert sum(x!=-100 for x in actual['labels'][1:])==5
        assert actual['labels'].count(2)==1 and actual['labels'][0]==-100
        assert all(l==-100 for l,tid in zip(actual['labels'],actual['input_ids']) if tid in [1,32000,32001])
    else:
        assert actual['labels'] is None and actual['prompt'].endswith('ASSISTANT:')
    if actual['pixel_shape']:
        with np.load(folder/(tag+'-pixels.npz'),allow_pickle=False) as saved:
            pixels=saved['pixel_values']
            assert list(pixels.shape)==actual['pixel_shape']
            assert hashlib.sha256(pixels.tobytes()).hexdigest()==actual['pixel_sha256']
for geometry in spec['geometry_policies']:
    folder=LAB/'results/real-inputs-v1'/geometry
    with np.load(folder/'training-batch.npz',allow_pickle=False) as train:
        assert train['input_ids'].shape[0]==24
        assert np.all(train['labels'][train['attention_mask']==0]==-100)
        assert (train['labels'][:,1:]!=-100).sum(axis=1).tolist()==[5]*24
    with np.load(folder/'inference-batch.npz',allow_pickle=False) as infer:
        assert infer['input_ids'].shape[0]==28
        assert 'labels' not in infer
        assert (infer['input_ids']==32000).sum()==(24+2+2+0+1)*576
        assert infer['pixel_values'].shape==(29,3,336,336)
# Square geometry unchanged, landscape input altered under explicit pad control.
for name,equal in [('red_circle_center-q1',True),('red_circle_left_landscape-q1',False)]:
    arrays=[]
    for geometry in spec['geometry_policies']:
        with np.load(LAB/'results/real-inputs-v1'/geometry/(name+'-infer-pixels.npz'),allow_pickle=False) as saved:
            arrays.append(saved['pixel_values'])
    assert np.array_equal(*arrays)==equal

tiny=read(ROOT/'research/connector-tiny-model-v1/report.json')
assert tiny['passed'] and tiny['check_count']==len(tiny['checks'])==28 and all(c['passed'] for c in tiny['checks'])
verify(tiny['source'])
assert tiny['pretrained_models_executed']==0 and tiny['random_tiny_models_executed']==1
boundary=read(ROOT/'research/connector-real-input-boundaries-v1.json')
assert boundary['check_count']==len(boundary['checks'])==14 and all(c['passed'] for c in boundary['checks'])
assert boundary['prepared_run_files_preserved']
docs=read(ROOT/'research/manifests/connector-distributed-docs-v1.json')
for doc in docs['records']:
    verify(doc['identity'])
    assert doc['reading_status']=='specified_web_sections_read_only'
protocol=LAB/'REAL_MODEL_PROTOCOL.md'
text=protocol.read_text('utf-8')
blocks=re.findall(r'```python\r?\n(.*?)\r?\n```',text,re.S)
assert len(blocks)==5
for i,code in enumerate(blocks,1):ast.parse(code,filename=f'REAL_MODEL_PROTOCOL.md block{i}')
scripts=[ROOT/'research/build-connector-model-protocol-v1.py',LAB/'real_model_io.py',LAB/'prepare_real_inputs.py',
         ROOT/'research/check-connector-tiny-model-v1.py',ROOT/'research/check-connector-real-input-boundaries-v1.py',Path(__file__)]
for p in scripts:ast.parse(p.read_text('utf-8'),filename=p.as_posix())
for name in ['real_model_io.py','prepare_real_inputs.py']:
    assert (LAB/name).read_bytes()==(LAB/'results/real-inputs-v1/source-copy'/(name+'.txt')).read_bytes()
# Links in authored documents must resolve; external URLs are cited sources, not local existence tests.
note=ROOT/'research/connector-model-protocol-validation-v1.md'
link_count=0
for p in [protocol,LAB/'README.md',note]:
    for target in re.findall(r'\]\(([^)]+)\)',p.read_text('utf-8')):
        if target.startswith(('http:','https:','#')):continue
        assert (p.parent/target.split('#')[0]).resolve().exists(),(p,target)
        link_count+=1
record=dict(created_utc=datetime.now(timezone.utc).isoformat(),
    status='complete_experiment_design_and_bounded_CPU_execution_accepted_not_pretrained_or_chapter_acceptance',
    artifacts=[identity(protocol),identity(LAB/'real-model-spec.json'),identity(note),identity(LAB/'README.md')],
    manifest_counts=manifest_counts,manifest_identities=[identity(p/'manifest.json') for p in [LAB/'real-model-inputs',LAB/'results/real-inputs-v1',ROOT/'research/connector-tiny-model-v1']],
    prepared_records=104,split_counts=dict(train=16,validation=4,test=4),diagnostic_inputs=4,
    prepared_report=identity(LAB/'results/real-inputs-v1/report.json'),
    tiny_checks=28,tiny_report=identity(ROOT/'research/connector-tiny-model-v1/report.json'),
    boundary_checks=14,boundary_report=identity(ROOT/'research/connector-real-input-boundaries-v1.json'),
    python_protocol_blocks_syntax_checked=5,protocol_model_blocks_executed=False,
    scripts_syntax_checked=[identity(p) for p in scripts],
    local_markdown_links_checked=link_count,prior_frozen_files_preserved=78,
    prior_freeze=identity(LAB/'input-freeze.json'),distributed_document_manifest=identity(ROOT/'research/manifests/connector-distributed-docs-v1.json'),
    execution_scope='real tokenizer/image processor104 records and one random13360-parameter HF CPU model; all real model weights absent',
    parameter_arithmetic=spec['parameter_arithmetic'],
    model_quality_results=False,pretrained_models_executed=0,random_tiny_models_executed=1,
    distributed_processes_executed=0,weights_downloaded=False,gpu_or_api_used=False,
    remaining=['1604 prose/derivations/exercises','original interactive component','site integration and QA'],
    unique_datawhale_full_reads_added=0,whole_goal='active; full scope unchanged; private backup only')
with OUT.open('x',encoding='utf-8',newline='\n') as f:f.write(json.dumps(record,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(dict(acceptance=identity(OUT),manifest_counts=manifest_counts,records=104,tiny_checks=28,boundary_checks=14),ensure_ascii=False))
