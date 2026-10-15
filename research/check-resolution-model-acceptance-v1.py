"""Accept saved protocol artifacts without rerunning successful processor/model calculations."""
import ast
from datetime import datetime,timezone
import hashlib
import json
from pathlib import Path
import re
import subprocess

import numpy as np

ROOT=Path(__file__).resolve().parents[1];LAB=ROOT/'labs/101-image-resolution';INPUT=LAB/'model-inputs-v1'
def read(path):return json.loads(path.read_text(encoding='utf-8'))
def identity(path):
    data=path.read_bytes();return dict(path=path.relative_to(ROOT).as_posix(),bytes=len(data),sha256=hashlib.sha256(data).hexdigest())


def main():
    verified={};checks=[]
    def verify(path,record):
        current=identity(path);assert current['bytes']==record['bytes'] and current['sha256']==record['sha256'],str(path)
        verified[current['path']]=current
    def check(name,condition,detail):
        assert condition,name
        checks.append(dict(name=name,passed=True,detail=detail))
    for freeze in [LAB/'input-freeze.json',INPUT/'freeze.json']:
        for record in read(freeze)['files']:verify(ROOT/record['path'],record)
    generator=read(INPUT/'origin.json')['generator'];verify(ROOT/generator['path'],generator)
    for asset in read(INPUT/'assets.json'):verify(ROOT/asset['path'],asset['identity'])
    check('old_and_new_inputs_unchanged',True,'15 original +10 new frozen files; original and derived image identities verified.')
    prepared=LAB/'results/model-inputs-v1';tiny=LAB/'results/tiny-model-v1'
    for folder,base in [(prepared,prepared),(tiny,LAB)]:
        for record in read(folder/'manifest.json')['files']:verify(base/record['path'],record)
    p=read(prepared/'report.json');t=read(tiny/'report.json')
    check('saved_processor_run',p['status']=='passed' and len(p['records'])==48 and len(p['batches'])==24
          and len(p['checks'])==173 and all(c['passed'] for c in p['checks']),
          '48 actual records,24 actual batches,173 checks; no generation or pretrained weights.')
    for script in ['model_io.py','prepare_model_inputs.py','score_predictions.py','pipeline.py','upstream.py']:
        assert (prepared/'source-copy'/script).read_bytes()==(LAB/script).read_bytes()
    assert (tiny/'source-copy.py').read_bytes()==(LAB/'check_tiny_model.py').read_bytes()
    check('executed_sources_current',True,'Prepared and tiny source copies exactly match present implementations.')
    for record in p['records']:
        folder=prepared/f"p{record['max_pixels']}"/record['id'];meta=read(folder/'training.json')
        with np.load(folder/'prompt.npz',allow_pickle=False) as prompt,np.load(folder/'training.npz',allow_pickle=False) as train:
            ids=train['input_ids'];spans=meta['assistant_spans']
            assert np.array_equal(prompt['pixel_values'],train['pixel_values'])
            assert np.array_equal(prompt['image_grid_thw'],train['image_grid_thw'])
            assert np.array_equal(prompt['input_ids'],ids[:,:meta['prompt_prefix_length']])
            for policy,selected in [('last_assistant',spans[-1:]),('all_assistants',spans)]:
                labels=train['labels_'+policy];positions=[i for s in selected for i in range(s['start'],s['end_exclusive'])]
                assert np.flatnonzero(labels[0]!=-100).tolist()==positions
                assert np.array_equal(labels[labels!=-100],ids[labels!=-100])
                assert int((labels[:,1:]!=-100).sum())==record['supervised_counts'][policy]
                assert all(ids[0,s['end_exclusive']-1]==151645 for s in selected)
                assert not np.any(np.isin(ids[labels!=-100],[151643,151644,151652,151653,151655,151656]))
    check('saved_label_spans',True,'All48 prompt/training image tensors and prefix IDs match; last/all masks exactly cover declared spans including im_end.')
    for record in p['batches']:
        with np.load(prepared/record['arrays']['path'],allow_pickle=False) as batch:
            assert batch['position_ids'].shape==(3,*batch['input_ids'].shape)
            if record['metadata']['policy']:
                assert np.all(batch['labels'][batch['attention_mask']==0]==-100)
                assert int((batch['labels'][:,1:]!=-100).sum())==record['metadata']['effective_targets']
    check('saved_batch_masks',True,'24 actual 3axis/padded batches; target counts excludepadding and use shifted-label denominator.')
    check('tiny_model_run',t['status']=='passed' and t['parameters']==18088 and len(t['checks'])==10 and all(c['passed'] for c in t['checks']),
          'Actual random small model,1 SGD update,2 sequential copies; no communication.')
    with np.load(tiny/'actual-arrays.npz',allow_pickle=False) as data:
        assert np.isfinite(data['right_logits']).all() and np.isfinite(data['left_logits']).all()
        assert np.allclose(data['simulated_average_gradient'],data['merger_gradient'],atol=2e-6,rtol=2e-5)
        assert np.allclose(data['after'],data['before']-0.01*data['merger_gradient'],atol=1e-7,rtol=1e-6)
    check('saved_tiny_arrays',True,'Stored full gradient and update match claimed numerical relations, no model rerun.')
    reference=read(ROOT/'research/resolution-model-reference-checks-v1.json')
    check('reference_before_implementation',reference['status']=='passed' and reference['implementation_absent']
          and len(reference['checks'])==9 and all(c['passed'] for c in reference['checks']),
          '9 checks including identical crop from distinct detail witnesses and parameter arithmetic.')
    helper=read(ROOT/'research/manifests/multimodal-resolution-model-helper-v1.json')
    for record in [helper['helper']['identity'],helper['helper']['installed_identity'],helper['license']['identity'],
                   helper['shard_metadata']['repository_identity'],helper['reused_distributed_manifest']]:verify(ROOT/record['path'],record)
    check('helper_source_identity',helper['helper']['installed_exact_match']
          and helper['helper']['identity']['sha256']==helper['helper']['installed_identity']['sha256'],
          'Pinned causal-loss helper; library4.57.3; original reading scopes retained.')
    scripts=[LAB/name for name in ['model_io.py','prepare_model_inputs.py','score_predictions.py','check_tiny_model.py']]+[
        ROOT/'research'/name for name in ['build-resolution-model-inputs-v1.py','check-resolution-model-reference-v1.py',
        'acquire-resolution-model-helper-v1.py','check-resolution-model-acceptance-v1.py']]
    for script in scripts:ast.parse(script.read_text(encoding='utf-8'),filename=str(script))
    protocol=LAB/'REAL_MODEL_PROTOCOL.md';text=protocol.read_text(encoding='utf-8')
    code_blocks=re.findall(r'```python\n(.*?)\n```',text,flags=re.S)
    for i,code in enumerate(code_blocks):ast.parse(code,filename=f'protocol-example-{i}')
    check('syntax_and_protocol_examples',True,dict(scripts=len(scripts),python_examples=len(code_blocks),
        limitation='AST syntax only for optional pretrained examples; no downloads or pretrained execution.'))
    documents=[protocol,LAB/'README.md',LAB/'CONTRACT.md',LAB/'SOURCES.md']
    links=0
    for document in documents:
        for target in re.findall(r'\]\(([^)]+)\)',document.read_text(encoding='utf-8')):
            if '://' in target:continue
            relative=target.split('#')[0]
            if relative:assert (document.parent/relative).resolve().exists(),(document,target)
            links+=1
    check('local_document_links',True,links)
    for key in ['model_weights','model_generation','gpu_used','video_processed']:assert p[key] is False
    for key in ['pretrained_weights','gpu_used','distributed_communication','model_generation']:assert t[key] is False
    check('scope_separation',True,'Prepared inputs, random model, planned pretrained/multiGPU experiments have distinct evidence/status.')
    paths=[helper['helper']['identity']['path'],helper['helper']['installed_identity']['path'],helper['license']['identity']['path']]
    output=subprocess.run(['git','check-ignore','-z','--stdin'],cwd=ROOT,
        input=b'\0'.join(x.encode('utf-8') for x in paths)+b'\0',capture_output=True,check=True).stdout
    check('upstream_not_committed',set(output.decode('utf-8').strip('\0').split('\0'))==set(paths),paths)
    resources=ROOT/'research/resolution-resource-arithmetic-v1.json';resource=read(resources)
    for source in resource['sources']:verify(ROOT/source['path'],source)
    check('arithmetic_metadata',resource['parameters']['total']*2==resource['storage_bytes']['all_bf16']==4417971200
          and resource['parameters']['merger']==34087936,'Metadata consistency; not a new weight payload measurement.')
    out=ROOT/'research/resolution-model-protocol-acceptance-v1.json';assert not out.exists()
    authored=documents+scripts+[resources,ROOT/'research/resolution-model-reference-checks-v1.json',
        ROOT/'research/resolution-model-protocol-validation-v1.md',ROOT/'research/manifests/multimodal-resolution-model-helper-v1.json']
    out.write_text(json.dumps(dict(created_utc=datetime.now(timezone.utc).isoformat(),status='passed',checks=checks,
        verified_file_count=len(verified),verified_files=list(verified.values()),current_authored_files=[identity(p) for p in authored],
        limits='Author acceptance of Lab101 protocol/CPU evidence; not1605/page acceptance, independent review, pretrained quality, GPU or distributed execution.'),
        ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(dict(checks=len(checks),verified_files=len(verified),report=identity(out)),ensure_ascii=False))


if __name__=='__main__':main()
