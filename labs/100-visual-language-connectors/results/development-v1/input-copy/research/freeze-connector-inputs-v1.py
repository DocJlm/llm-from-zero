"""Freeze authored inputs and independently checked references before pipeline.py."""
from datetime import datetime, timezone
from pathlib import Path
import ast
import hashlib
import json
import re

ROOT=Path(__file__).resolve().parents[1]
LAB=ROOT/'labs/100-visual-language-connectors'


def read(path):return json.loads(path.read_text(encoding='utf-8'))
def identity(path):
    b=path.read_bytes()
    return dict(path=path.relative_to(ROOT).as_posix(),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def check(item):assert identity(ROOT/item['path'])==item,item['path']


def main():
    output=LAB/'input-freeze.json'
    assert not output.exists() and not (LAB/'pipeline.py').exists() and not (LAB/'run.py').exists()
    cases=read(LAB/'cases.json')['cases'];expected=read(LAB/'expectations.json')
    refs=read(ROOT/'research/connector-reference-checks-v1.json')
    assert len(cases)==66 and len({c['case_id'] for c in cases})==66
    assert refs['check_count']==105 and all(c['passed'] for c in refs['checks'])
    for k in ['source','input_generator','cases','expectations']:check(refs[k])
    check(read(LAB/'input-origin.json')['generator'])
    for item in read(LAB/'sources.json')['records']:check(item)
    fixtures=[];routes=set()
    for c in cases:
        p=(LAB/c['input']).resolve()
        assert p.is_relative_to((LAB/'fixtures').resolve()) and p.is_file()
        fixtures.append(p)
        if c['expected_status']=='complete':
            document=read(p);routes.add(document['route'])
            assert set(document)=={'schema_version','route','data'} and type(document['schema_version']) is int and document['schema_version']==1
            assert c['case_id'] in expected['success']
        else:assert expected['rejections'][c['case_id']]==dict(status='rejected',stage=c['expected_stage'],error=c['expected_error'])
    assert len(fixtures)==len(set(fixtures))==len(list((LAB/'fixtures').glob('*.json')))
    schema=read(LAB/'input.schema.json')
    assert {branch['properties']['route']['const'] for branch in schema['oneOf']}==routes
    for b in schema['oneOf']:
        assert set(b['properties']['data']['required'])==set(b['properties']['data']['properties'])
    for p in [LAB/'SOURCES.md',LAB/'README.md']:
        for target in re.findall(r'\]\(([^)#]+)',p.read_text(encoding='utf-8')):
            assert (p.parent/target).resolve().is_file(),target
    scripts=[ROOT/f'research/{s}' for s in ['build-connector-inputs-v1.py','build-connector-reference-v1.py','freeze-connector-inputs-v1.py']]
    for p in scripts:ast.parse(p.read_text(encoding='utf-8'),filename=str(p))
    names=['cases.json','input.schema.json','expectations.json','CONTRACT.md','sources.json','SOURCES.md','input-origin.json','requirements.txt']
    files=fixtures+[LAB/n for n in names]+scripts+[ROOT/'research/connector-reference-checks-v1.json']
    payload=dict(schema_version=1,status='inputs_and_Decimal_reference_frozen_before_tested_processor',
                 created_utc=datetime.now(timezone.utc).isoformat(),case_count=66,success_cases=38,authored_rejections=28,
                 reference_checks_passed=105,processor_exists=False,runner_exists=False,
                 schema_validation_scope='route/required-key structure checked; external jsonschema engine unavailable (8de1e4), no engine validation claimed',
                 runtime_rejections_verified=False,models_executed=0,root='project root',
                 files=[identity(p) for p in sorted(files,key=lambda p:p.as_posix())])
    assert len({item['path'] for item in payload['files']})==len(files)
    with output.open('x',encoding='utf-8',newline='\n') as f:
        f.write(json.dumps(payload,ensure_ascii=False,indent=2,allow_nan=False)+'\n')
    print(json.dumps(dict(freeze=identity(output),frozen_files=len(files),reference_checks=105,processor_exists=False)))


if __name__=='__main__':main()
