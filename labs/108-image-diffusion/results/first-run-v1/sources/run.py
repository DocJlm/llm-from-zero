"""One-shot offline Lab108 A runner, with immutable inputs and actual result files."""
import argparse
import copy
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path
import platform
import re
import sys

from schema import ContractError, fail, number, prepare, strict_load
from core import VERSION, calculate
from verify import validate_reference, verify_result

HERE=Path(__file__).resolve().parent


def keys(value, required, optional=()):
    if not isinstance(value,dict) or not set(required)<=value.keys() or set(value)-set(required)-set(optional):
        fail('schema','Missing or unknown object fields')


def identifier(value):
    if not isinstance(value,str) or not re.fullmatch(r'[A-Za-z0-9_-]{1,32}',value):
        fail('schema','Invalid case identifier')


def documents(inputs,reference):
    keys(inputs,('schema','scope','cases','rejections','actual_results'))
    keys(reference,('schema','status','tolerance','cases','actual_results'))
    if inputs['schema']!='image-diffusion-a-inputs-v1' or reference['schema']!='image-diffusion-a-reference-v1':
        fail('schema','Unknown document version')
    if inputs['actual_results'] is not None or reference['actual_results'] is not None:
        fail('schema','Authored documents must not embed runtime results')
    if not isinstance(inputs['scope'],str) or reference['status']!='authored_analytic_reference_before_implementation':
        fail('schema','Invalid authored metadata')
    if any(not isinstance(d[k],list) or not 1<=len(d[k])<=128 for d,k in [(inputs,'cases'),(inputs,'rejections'),(reference,'cases')]):
        fail('schema','Expected nonempty bounded case lists')
    keys(reference['tolerance'],('absolute','relative'))
    for value in reference['tolerance'].values():
        if type(value) not in (int,float) or not 0<=number(value)<=1e-12:
            fail('schema','Comparison tolerance must be finite and no greater than1e-12')
    prepared=[]; ids=[]
    for row in inputs['cases']:
        if not isinstance(row,dict):fail('schema','Normal case must be an object')
        identifier(row.get('id'));ids.append(row['id']);prepared.append(prepare(row))
    rejections=[]
    for row in inputs['rejections']:
        keys(row,('id','case','expected_error'),('reason',))
        identifier(row['id']);ids.append(row['id'])
        if not isinstance(row['expected_error'],str) or ('reason' in row and not isinstance(row['reason'],str)):
            fail('schema','Invalid rejection metadata')
        try:prepare(row['case'])
        except ContractError as error:rejections.append({'code':error.code,'detail':str(error)})
        else:rejections.append(None)
    refs={}
    for row in reference['cases']:
        if not isinstance(row,dict) or len(row)<2:fail('schema','Invalid reference case')
        identifier(row.get('id'))
        if row['id'] in refs:fail('schema','Duplicate reference identifier')
        refs[row['id']]=row
    if len(ids)!=len(set(ids)) or set(refs)!={r['id'] for r in inputs['cases']}:
        fail('schema','Case identifiers must be unique and references must match normal cases')
    for row in inputs['cases']:
        validate_reference(refs[row['id']],row['op'])
    return prepared,rejections,refs


def finite(result):
    if isinstance(result,float) and not math.isfinite(result):
        fail('calculation_nonfinite','Nonfinite calculation result')
    if isinstance(result,dict):
        for value in result.values():finite(value)
    elif isinstance(result,list):
        for value in result:finite(value)


def save(path,doc):
    text=json.dumps(doc,ensure_ascii=False,allow_nan=False,indent=2)+'\n'
    with path.open('x',encoding='utf-8',newline='\n') as stream:stream.write(text)


def identity(path):
    b=path.read_bytes()
    return {'name':path.name,'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}


def main(argv=None):
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--input',type=Path,default=HERE/'a-inputs-v1.json')
    ap.add_argument('--reference',type=Path,default=HERE/'a-reference-v1.json')
    ap.add_argument('--out',required=True,type=Path)
    args=ap.parse_args(argv)
    try:
        if args.out.exists() or args.out.is_symlink():fail('output_exists','Output path must not already exist')
        input_bytes,inputs=strict_load(args.input); reference_bytes,reference=strict_load(args.reference)
        prepared,rejections,refs=documents(inputs,reference)
        # No calculation has run before every document/case has passed the preflight.
        args.out.mkdir(parents=True,exist_ok=False)
    except (OSError,ValueError,TypeError,RecursionError) as error:
        print(json.dumps({'status':'cli_error','code':getattr(error,'code','input_error'),'detail':str(error)}),file=sys.stderr)
        return 2
    started=datetime.now(timezone.utc).isoformat(); rows=[]; errors=[]
    try:
        (args.out/'input.json').write_bytes(input_bytes);(args.out/'reference.json').write_bytes(reference_bytes)
        sources=args.out/'sources';sources.mkdir()
        for name in ['schema.py','core.py','verify.py','run.py','A_SPEC_V1.md','A_IMPLEMENTATION_V1.md']:
            (sources/name).write_bytes((HERE/name).read_bytes())
        (args.out/'cases').mkdir()
        for raw,c in zip(inputs['cases'],prepared):
            snapshot=copy.deepcopy(c)
            row={'id':raw['id'],'input':raw,'status':'not_computed','actual':None,'verification':None}
            try:
                result=calculate(c);finite(result)
                if c!=snapshot:fail('input_mutation','Calculator changed its input')
                # The calculator has no access to refs; comparison follows a completed result.
                row.update(status='computed',actual=result)
                row['verification']=verify_result(result,refs[raw['id']],raw,reference['tolerance'])
                if not row['verification']['passed']:errors.append({'id':raw['id'],'code':'reference_mismatch'})
            except Exception as error:
                row['status']='calculation_or_check_error';row['error']={'type':type(error).__name__,'code':getattr(error,'code','runtime_error'),'detail':str(error)}
                errors.append({'id':raw['id'],**row['error']})
            save(args.out/'cases'/(raw['id']+'.json'),row);rows.append(row)
        rejection_rows=[]
        for raw,error in zip(inputs['rejections'],rejections):
            passed=error is not None and error['code']==raw['expected_error']
            row={'id':raw['id'],'input':raw['case'],'expected_error':raw['expected_error'],
                 'status':'rejected' if error else 'unexpectedly_accepted','actual_error':error,'passed':passed,
                 'input_sha256':hashlib.sha256(json.dumps(raw['case'],sort_keys=True,allow_nan=False).encode()).hexdigest()}
            rejection_rows.append(row)
            if not passed:errors.append({'id':raw['id'],'code':'rejection_mismatch'})
        save(args.out/'rejections.json',rejection_rows);save(args.out/'errors.json',errors)
        report={'scope':'Authored finite CPU arithmetic, not TensorFlow/model/training/random-sampling verification',
                'implementation':VERSION,'python':platform.python_version(),'platform':platform.platform(),
                'started_at':started,'finished_at':datetime.now(timezone.utc).isoformat(),
                'input':identity(args.out/'input.json'),'reference':identity(args.out/'reference.json'),
                'sources':[identity(p) for p in sorted(sources.iterdir())],
                'normal_cases':len(rows),'normal_passed':sum(r['status']=='computed' and r['verification']['passed'] for r in rows),
                'rejection_cases':len(rejection_rows),'rejection_passed':sum(r['passed'] for r in rejection_rows),
                'checks':sum(r['verification']['count'] for r in rows if r['verification']),
                'error_count':len(errors),'passed':not errors,
                'files':[{'path':p.relative_to(args.out).as_posix(),**identity(p)} for p in sorted(args.out.rglob('*')) if p.is_file()]}
        save(args.out/'report.json',report)
        print(json.dumps({k:report[k] for k in ['scope','normal_cases','normal_passed','rejection_cases','rejection_passed','checks','passed']}))
        return 0 if report['passed'] else 1
    except Exception as error:
        diagnostic={'status':'runner_failure','type':type(error).__name__,'detail':str(error),'started_at':started}
        try:save(args.out/'runner-failure.json',diagnostic)
        except OSError:pass
        print(json.dumps(diagnostic),file=sys.stderr);return 1


if __name__=='__main__':raise SystemExit(main())
