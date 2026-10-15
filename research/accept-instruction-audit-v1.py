"""Accept saved Lab102 data-audit evidence without rerunning cases or models."""
import ast
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re

ROOT=Path(__file__).resolve().parents[1]
LAB=ROOT/'labs/102-multimodal-instruction'
REPORT=ROOT/'research/instruction-audit-acceptance-v1.json'


def identity(path):
    raw=path.read_bytes()
    return dict(path=path.relative_to(ROOT).as_posix(),bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())


def read(path):return json.loads(path.read_text(encoding='utf-8'))


def main():
    assert not REPORT.exists()
    inventory={}
    freeze=read(LAB/'inputs-v1/freeze.json')
    for expected in freeze['files']+freeze['authoring_files']+[freeze['author_review']]:
        assert identity(ROOT/expected['path'])==expected
        inventory[expected['path']]=expected
    summaries=[]
    for name,expected_count,expected_passed,full in [('audit-v1',36,32,True),('audit-v2',36,36,True),('audit-subset-v1',1,1,False)]:
        directory=LAB/'results'/name
        manifest=read(directory/'manifest.json')
        for expected in manifest['files']:
            assert identity(ROOT/expected['path'])==expected
            inventory[expected['path']]=expected
        inventory[(directory/'manifest.json').relative_to(ROOT).as_posix()]=identity(directory/'manifest.json')
        report=read(directory/'report.json')
        rows=[json.loads(x) for x in (directory/'case-results.jsonl').read_text(encoding='utf-8').splitlines()]
        assert len(rows)==report['executed']==expected_count
        assert sum(row['passed'] for row in rows)==report['passed']==expected_passed
        assert report['full_matrix'] is full and report['frozen_inputs_unchanged']
        assert report['unexecuted']['model_cases']==16 and not report['unexecuted']['model_forward']
        for expected in freeze['files']:
            relative=(ROOT/expected['path']).relative_to(LAB/'inputs-v1')
            actual=identity(directory/'input-copy'/relative)
            assert actual['bytes']==expected['bytes'] and actual['sha256']==expected['sha256']
        for recorded in report['implementation']:
            snap=identity(directory/'source-copy'/Path(recorded['path']).name)
            assert snap['bytes']==recorded['bytes'] and snap['sha256']==recorded['sha256']
            if name!='audit-v1':assert identity(ROOT/recorded['path'])==recorded
        if name=='audit-v1':assert report['failed_ids']==['A01','A29','A30','A36'] and report['status']=='failed'
        if name=='audit-v2':assert len(report['hand_reference_result']['checks'])==6 and report['hand_reference_result']['passed']
        if name=='audit-subset-v1':assert report['hand_reference_result']['executed'] is False and report['requested_ids']==['A36']
        summaries.append(dict(name=name,status=report['status'],executed=expected_count,passed=expected_passed,full_matrix=full,identity=identity(directory/'report.json')))
    cli_path=ROOT/'research/instruction-audit-cli-checks-v1.json';cli=read(cli_path)
    assert len(cli['checks'])==3 and all(c['returncode']==2 and c['no_output_created'] for c in cli['checks'])
    assert cli['existing_report_sha256_unchanged']==identity(LAB/'results/audit-v2/report.json')['sha256']
    inventory[cli_path.relative_to(ROOT).as_posix()]=identity(cli_path)
    scripts=[LAB/'audit.py',LAB/'run.py',Path(__file__).resolve()]
    for path in scripts:ast.parse(path.read_text(encoding='utf-8'),filename=str(path))
    # Check the separation from frozen expected outcomes, not a claim of formal information-flow proof.
    audit_text=(LAB/'audit.py').read_text(encoding='utf-8')
    assert all(name not in audit_text for name in ['author-reference.json','audit-cases.json','author-answers.json','build_inputs'])
    documents=[LAB/'README.md',LAB/'CONTRACT.md',ROOT/'research/reading/multimodal-instruction-data-audit-v1.md']
    link_count=0
    for path in documents:
        for target in re.findall(r'\]\(([^)]+)\)',path.read_text(encoding='utf-8')):
            if '://' not in target:
                assert (path.parent/target.split('#',1)[0]).exists(),target
                link_count+=1
    for path in scripts+documents:
        inventory[path.relative_to(ROOT).as_posix()]=identity(path)
    assert not (LAB/'audit_model_inputs.py').exists()
    assert not (ROOT/'docs/zh-cn/course/16-multimodal/multimodal-instruction-data.md').exists()
    payload=dict(created_utc=datetime.now(timezone.utc).isoformat(),status='saved_data_audit_evidence_accepted',
                 runs=summaries,checks=dict(original_frozen_files=55,authoring_files_unchanged=6,
                    final_full_data_cases=36,hand_reference_groups=6,cli_guards=3,subset_cases=1,
                    python_ast=3,local_links=link_count,no_case_expected_file_reads_in_auditor=True,
                    model_cases_executed=0,formal_chapter_absent=True),identities=list(inventory.values()),
                 limits='Manifest and saved-outcome checks plus documented author review; not a model run, full training acceptance, independent review or whole-book completion.')
    REPORT.write_text(json.dumps(payload,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(dict(report=identity(REPORT),identities=len(inventory),checks=payload['checks'])))


if __name__=='__main__':main()
