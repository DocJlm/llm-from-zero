"""Adversarial bounded-input checks; preserve successful preparation, do not rerun it."""
import copy
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

os.environ["HF_HUB_OFFLINE"]="1"
os.environ["TRANSFORMERS_OFFLINE"]="1"
ROOT=Path(__file__).resolve().parents[1]
LAB=ROOT/"labs/100-visual-language-connectors"
sys.path.insert(0,str(LAB))
from real_model_io import read, load_local, prepare, collate

OUT=ROOT/"research/connector-real-input-boundaries-v1.json"
assert not OUT.exists()
model_dir=ROOT/".references/multimodal-connector/model-intake-v1/model"
spec,processor=load_local(model_dir)
data=read(LAB/"real-model-inputs/dataset.json")
images={x['image_id']:x for x in data['images']}
base=data['examples'][0]
cases=[]
for name,changes,message in [
    ('reserved_image',dict(question='Read <image> now.'),'reserved token'),
    ('reserved_role',dict(answer='USER: red circle'),'reserved token'),
    ('empty_answer',dict(answer=' '),'nonempty ordinary'),
    ('unknown_image',dict(image_ids=['not-in-manifest']),'unknown image'),
    ('duplicate_image',dict(image_ids=[base['image_ids'][0]]*2),'duplicate image'),
    ('missing_eos_policy',dict(eos_supervised=False),'requires one explicit EOS'),
    ('expanded_context_overflow',dict(question='shape '*4500),'exceeds context'),
]:
    cases.append((name,dict(base,**changes),message))
records=[]
for name,example,wanted in cases:
    try:
        prepare(example,images,processor,training=True)
    except ValueError as exc:
        assert wanted in str(exc),(name,str(exc))
        records.append(dict(name=name,error_type=type(exc).__name__,message=str(exc),expected_substring=wanted,passed=True))
    else:
        raise AssertionError(name+' did not reject')
row=prepare(base,images,processor,training=True)
bad=copy.deepcopy(row);bad['input_ids']=[0 if x==32000 else x for x in bad['input_ids']]
bad_pixels=copy.deepcopy(row);bad_pixels['pixel_values']=None
for name,rows,wanted in [('wrong_per_row_markers',[bad],'per-row image count'),
                         ('missing_pixels',[bad_pixels],'per-row pixel count'),
                         ('mixed_mode',[dict(row,training=False)],'one mode'),
                         ('empty_batch',[],'nonempty batch'),
                         ('mixed_geometry',[row,dict(row,geometry='author_pad_then_native')],'one geometry')]:
    try:collate(rows,training=True)
    except ValueError as exc:
        assert wanted in str(exc),(name,str(exc))
        records.append(dict(name=name,error_type=type(exc).__name__,message=str(exc),expected_substring=wanted,passed=True))
    else:raise AssertionError(name+' did not reject')

manifest_path=LAB/'results/real-inputs-v1/manifest.json'
before=manifest_path.read_bytes()
for name,destination in [('existing_output',LAB/'results/real-inputs-v1'),
                          ('outside_lab',ROOT/'research/not-a-lab-result')]:
    command=[sys.executable,str(LAB/'prepare_real_inputs.py'),'--model-dir',str(model_dir),'--output',str(destination)]
    run=subprocess.run(command,capture_output=True,text=True,encoding='utf-8')
    assert run.returncode==2 and 'output must be a new directory' in run.stderr
    records.append(dict(name=name,exit_code=run.returncode,stdout=run.stdout,stderr=run.stderr,passed=True))
assert before==manifest_path.read_bytes()
for entry in read(manifest_path)['files']:
    b=(manifest_path.parent/entry['path']).read_bytes()
    assert len(b)==entry['bytes'] and hashlib.sha256(b).hexdigest()==entry['sha256']
with OUT.open('x',encoding='utf-8',newline='\n') as f:
    f.write(json.dumps(dict(status='bounded_input_rejections_passed',checks=records,check_count=len(records),
        prepared_run_files_preserved=True,weights_downloaded=False,pretrained_models_executed=0,gpu_or_api_used=False),
        ensure_ascii=False,indent=2)+'\n')
print(json.dumps(dict(output=str(OUT),checks=len(records),passed=True)))
