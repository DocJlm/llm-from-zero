"""Exercise new learner CLIs, without rerunning any historical Lab111 experiment."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib
import json
import math
import subprocess
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[1]
HERE=ROOT/'labs/111-flow-matching'
OUT=HERE/'results/reader-interface-v1'


def identity(path):
    b=path.read_bytes()
    return {'path':path.relative_to(ROOT).as_posix(),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}


def run(script,*args,cwd=ROOT,code=0):
    p=subprocess.run([sys.executable,'-X','utf8',str(HERE/script),*map(str,args)],cwd=cwd,capture_output=True,text=True,encoding='utf8')
    assert p.returncode==code,(script,args,p.returncode,p.stderr)
    return json.loads(p.stdout) if code==0 else {'exit_code':p.returncode,'stderr':p.stderr}


def close(a,b,tol=1e-12):
    assert len(a)==len(b)
    assert max(abs(x-y) for x,y in zip(a,b))<=tol,(a,b)


def main():
    assert not OUT.exists(),'Use a new report version; never overwrite saved evidence'
    OUT.mkdir()
    checks=[]
    def record(name,evidence):checks.append({'name':name,'passed':True,'evidence':evidence})
    pair=run('a_playground.py','pair')
    r=pair['result'];close(r['position'],[1.5,0,.5,2]);close(r['velocity'],[-2,4,2,-4])
    close(r['Euler_next'],[1.3,.4,.7,1.6]);assert r['local_error_L2']<1e-14
    record('default_four_coordinate_path',pair)
    curve=run('a_playground.py','pair','--path','cosine')
    assert .03<curve['result']['local_error_L2']<.06
    record('curved_path_has_nonzero_local_Euler_error',curve)
    for t,endpoint in [('0',[2,-1,0,3]),('1',[0,3,2,-1])]:
        endpoint_run=run('a_playground.py','pair','--path','cosine','--time',t,'--dt','0')
        close(endpoint_run['result']['position'],endpoint,0)
    record('cosine_endpoints_exact',{'endpoints':[[2,-1,0,3],[0,3,2,-1]]})
    invalid=[['pair','--noise','1','2','--target','1'],['pair','--time','.95','--dt','.1'],
             ['pair','--noise','nan'],['pair','--dt','-.1'],['gaussian','--method','rk4','--nfe','6'],
             ['budget','--nfe','0'],['budget','--nfe','4100']]
    rejected=[run('a_playground.py',*a,code=2) for a in invalid]
    record('invalid_inputs_rejected',{'arguments':invalid,'observed_exit_codes':[r['exit_code'] for r in rejected]})
    single=run('a_playground.py','gaussian','--nfe','1')
    close(single['result']['numerical_endpoint'],[2,-1],0)
    close(single['result']['true_field_exact_endpoint'],[3,0],0)
    record('Euler_one_step_collapses_to_mean',single)
    budget=run('a_playground.py','budget','--nfe','16')
    r=budget['result'];assert r['total_field_evaluations']==48
    assert [v['steps'] for v in r['methods']]==[16,8,4]
    assert [v['field_evaluations'] for v in r['methods']]==[16]*3
    assert all(v['solver_error_L2']==v['endpoint_error_L2'] for v in r['methods'])
    assert max(v['endpoint_error_L2'] for v in r['methods'])<.15
    record('same_NFE_different_steps_known_exact_endpoint',budget)
    biased=run('a_playground.py','gaussian','--method','rk4','--nfe','64','--bias','.2')
    r=biased['result'];assert r['solver_error_L2']<1e-5
    assert .249<r['given_field_bias_error_L2']<.25
    close([a+b for a,b in zip(r['solver_error_vector'],r['given_field_bias_error_vector'])],r['endpoint_error_vector'])
    record('small_solver_error_does_not_remove_given_field_bias',biased)
    long=run('a_playground.py','gaussian','--nfe','4096')
    assert len(long['result']['saved_path'])<=34 and long['result']['field_evaluations']==4096
    record('large_allowed_budget_counts_all_calls_but_limits_trace',{'nfe':4096,'trace_points':len(long['result']['saved_path'])})
    saved=OUT/'learner-example.json'
    run('a_playground.py','pair','--output',saved)
    old=saved.read_bytes();run('a_playground.py','pair','--path','cosine','--output',saved,code=2)
    assert saved.read_bytes()==old
    bad=OUT/'must-not-exist.json'
    run('a_playground.py','pair','--time','2','--output',bad,code=2);assert not bad.exists()
    record('exclusive_output_preserves_existing_bytes_and_invalid_input_creates_no_file',identity(saved))
    index=run('a_read_evidence.py')
    assert index['verified_report_files']==12
    assert sum(v['cases'] for v in index['groups'])==110
    assert sum(v['recorded_passed'] for v in index['groups'])==109
    assert sum(v['recorded_failed'] for v in index['groups'])==1
    record('read_saved_cases_does_not_rerun_them',index)
    failures=run('a_read_evidence.py','--group','solvers','--failures-only')
    assert len(failures['saved_failed_cases'])==1
    assert failures['saved_failed_cases'][0]['saved_case']['passed'] is False
    fp32=run('a_read_evidence.py','--group','likelihood-fp32','--case','1')
    assert fp32['saved_case']['passed'] is True
    record('historical_failure_and_scoped_followup_remain_separate',{'failure':failures,'followup':fp32})
    invalid_reader=[['--group','unknown'],['--case','1'],['--group','solvers','--case','0'],
                    ['--group','solvers','--case','17'],['--group','solvers','--case','1','--failures-only']]
    for args in invalid_reader:run('a_read_evidence.py',*args,code=2)
    record('invalid_evidence_selections_rejected',{'arguments':invalid_reader,'exit_code':2})
    before=[identity(HERE/g['report']) for g in json.loads((HERE/'a-evidence-index-v1.json').read_text('utf8'))['groups']]
    with tempfile.TemporaryDirectory(prefix='lab111-reader-') as directory:
        elsewhere=run('a_read_evidence.py','--group','d-mechanisms','--case','1',cwd=Path(directory))
        assert elsewhere['new_checks_run']==0 and elsewhere['files_written']==0
        isolated=Path(directory)/'isolated';isolated.mkdir()
        (isolated/'a_read_evidence.py').write_bytes((HERE/'a_read_evidence.py').read_bytes())
        data=json.loads((HERE/'a-evidence-index-v1.json').read_text('utf8'))
        (isolated/'a-evidence-index-v1.json').write_text(json.dumps(data),encoding='utf8')
        for group in data['groups']:
            dest=isolated/group['report'];dest.parent.mkdir(parents=True,exist_ok=True)
            dest.write_bytes((HERE/group['report']).read_bytes())
        p=subprocess.run([sys.executable,'-X','utf8',str(isolated/'a_read_evidence.py')],cwd=directory,capture_output=True)
        assert p.returncode==0
        changed=isolated/data['groups'][0]['report'];changed.write_bytes(changed.read_bytes()+b' ')
        p=subprocess.run([sys.executable,'-X','utf8',str(isolated/'a_read_evidence.py')],cwd=directory,capture_output=True)
        assert p.returncode==2 and '身份不匹配' in p.stderr.decode('utf8')
    after=[identity(ROOT/g['path']) for g in before];assert after==before
    record('cache_free_reader_and_tamper_detection_in_disposable_copy',{'upstream_cache_copied':False,'tampered_copy_exit_code':2,'original_reports_unchanged':True})
    report={'created_at':datetime.now(timezone.utc).isoformat(),'scope':'new learner CLI end-to-end checks; historical 110 cases only read, not rerun',
            'scripts':[identity(HERE/'a_playground.py'),identity(HERE/'a_read_evidence.py'),identity(Path(__file__))],
            'checks':checks,'passed':all(x['passed'] for x in checks),'learned_model_runs':0,'optimizer_updates':0,
            'network_access':False,'historical_reports_before':before,'historical_reports_after':after}
    (OUT/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf8',newline='\n')
    print(json.dumps({'checks':len(checks),'passed':report['passed'],'new_report':str(OUT/'report.json')},ensure_ascii=False))


if __name__=='__main__':main()
