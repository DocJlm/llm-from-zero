"""Validate the saved Lab101 evidence; do not rerun already successful experiments."""
import ast
from datetime import datetime,timezone
import hashlib
import json
from pathlib import Path
import subprocess

import numpy as np
from PIL import Image

ROOT=Path(__file__).resolve().parents[1]
LAB=ROOT/'labs/101-image-resolution'


def read(path):return json.loads(path.read_text(encoding='utf-8'))
def identity(path):
    data=path.read_bytes()
    return dict(path=path.relative_to(ROOT).as_posix(),bytes=len(data),sha256=hashlib.sha256(data).hexdigest())


def main():
    verified={};checks=[]
    def verify(path,record):
        actual=identity(path)
        assert all(actual[k]==record[k] for k in ('bytes','sha256')),str(path)
        verified[actual['path']]=actual
    def check(name,ok,detail):
        assert ok,name
        checks.append(dict(name=name,passed=True,detail=detail))
    freeze=read(LAB/'input-freeze.json')
    for record in freeze['files']:verify(ROOT/record['path'],record)
    origin=read(LAB/'input-origin.json');verify(ROOT/origin['generator']['path'],origin['generator'])
    check('frozen_inputs_unchanged',len(freeze['files'])==15 and freeze['implementation_absent'],
          'Execution evidence407f49/29ad67 preceded implementation; frozen manifest records that stage.')
    full=read(LAB/'results/development-v1/report.json');subset=read(LAB/'results/subset-v1/report.json')
    for name in ['development-v1','subset-v1']:
        base=LAB/'results'/name;manifest=read(base/'manifest.json')
        for record in manifest['files']:verify(base/record['path'],record)
        for record in freeze['files']:
            relative=(ROOT/record['path']).relative_to(LAB)
            assert (base/'input-copy'/relative).read_bytes()==(LAB/relative).read_bytes()
        for script in ['pipeline.py','upstream.py','run.py','requirements.txt']:
            assert (base/'source-copy'/script).read_bytes()==(LAB/script).read_bytes()
    check('full_run_saved',full['status']=='passed' and full['full_matrix'] and len(full['results'])==47
          and full['passed_cases']==47 and full['observed_rejections']==18 and full['upstream_checks']==30,
          dict(case_count=47,expected_rejections=18,upstream_checks=30))
    check('subset_not_misrepresented',subset['status']=='passed' and not subset['full_matrix']
          and subset['selected_cases']==['D01'] and 'backend' not in subset,'One D01 case; no Transformer backend initialized.')
    expectations=read(LAB/'expectations.json')
    with np.load(LAB/'reference-arrays.npz',allow_pickle=False) as references:
        for result in full['results']:
            assert result['passed'] and not result['differences'] and all(c['passed'] for c in result['upstream'])
            expected=expectations[result['id']];trace=read(LAB/'results/development-v1/cases'/result['id']/'trace.json')
            assert trace['status']==expected['status']
            if expected['status']=='rejected':assert trace['code']==expected['code']
            if 'reference' in expected:
                actual=np.load(LAB/'results/development-v1/cases'/result['id']/'actual.npy',allow_pickle=False)
                assert np.array_equal(actual,references[expected['reference']])
    check('traces_arrays_and_comparisons',True,'47 trace statuses and18 codes;3 arrays;all saved comparisons/upstream checks.')
    supplementary=ROOT/'research/resolution-lab-supplement-v1'
    for record in read(supplementary/'manifest.json')['files']:verify(ROOT/record['path'],record)
    extra=read(supplementary/'report.json')
    check('supplement_checks',extra['status']=='passed' and len(extra['checks'])==12
          and all(c['passed'] for c in extra['checks']),
          '4 actual resize pixel comparisons,2 card context lengths,4 synthetic output corruptions,2 CLI checks.')
    assert (supplementary/'source-copy.py').read_bytes()==(ROOT/'research/check-resolution-lab-supplement-v1.py').read_bytes()
    for crop in extra['crops']:
        with Image.open(ROOT/crop['file']['path']) as im:assert list(im.size)==crop['size']
    check('native_views_and_crops',len(read(LAB/'results/development-v1/view-manifest.json')['records'])==10
          and len(extra['crops'])==8,'Native images preserved; display sheets do not replace input images.')
    reference=read(ROOT/'research/resolution-reference-checks-v1.json')
    check('reference_stage',reference['status']=='passed' and reference['implementation_absent']
          and len(reference['checks'])==28 and all(c['passed'] for c in reference['checks']),
          'Frozen reference acceptance before the implementation; not a rerun after seeing outputs.')
    check('no_weight_or_gpu_claims',not any(full[k] for k in ('model_weights','model_generation','gpu_used','video_processed')),
          'CPU geometry/processing only; no model quality results.')
    scripts=[p for p in LAB.glob('*.py')]+[ROOT/'research'/name for name in (
        'build-resolution-inputs-v1.py','check-resolution-reference-v1.py','check-resolution-lab-supplement-v1.py',
        'check-resolution-lab-acceptance-v1.py')]
    for path in scripts:ast.parse(path.read_text(encoding='utf-8'),filename=str(path))
    check('syntax',True,[p.relative_to(ROOT).as_posix() for p in scripts])
    ignored=['.references/multimodal-resolution/internvl15-code-v1/README.md',
             '.references/multimodal-resolution/internvl15-code-v1/modeling_internvl_chat.py',
             '.references/multimodal-resolution/qwen2-vl-code-v1/model/config.json',
             '.venv-resolution/pyvenv.cfg']
    output=subprocess.run(['git','check-ignore','-z','--stdin'],cwd=ROOT,
        input=b'\0'.join(s.encode('utf-8') for s in ignored)+b'\0',capture_output=True,check=True).stdout
    check('upstream_environment_excluded',set(output.decode('utf-8').strip('\0').split('\0'))==set(ignored),ignored)
    extras=[ROOT/'research/resolution-reference-checks-v1.json',ROOT/'research/resolution-lab-validation-v1.md']
    authors=list(LAB.glob('*.md'))+scripts+extras
    report=dict(created_utc=datetime.now(timezone.utc).isoformat(),status='passed',checks=checks,
        verified_file_count=len(verified),verified_files=list(verified.values()),
        current_authored_files=[identity(p) for p in authors],
        fixed_source_reading=dict(path='.venv-dense/Lib/site-packages/PIL/Image.py',
            identity=identity(ROOT/'.venv-dense/Lib/site-packages/PIL/Image.py'),read_range=[2336,2373],
            evidence='73af02; versioned official Pillow web reference turn690view0 used only for API context'),
        scope='Lab101 first CPU batch only. Model resource/training protocol, remaining planned extensions,1605 and website acceptance still incomplete.')
    path=ROOT/'research/resolution-lab-acceptance-v1.json';assert not path.exists()
    path.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(dict(checks=len(checks),verified_file_count=len(verified),report=identity(path)),ensure_ascii=False))


if __name__=='__main__':main()
