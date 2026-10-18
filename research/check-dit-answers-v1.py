"""Check new worked examples and the evidence reader; no previous numerical script runs."""
from datetime import datetime, timezone
from fractions import Fraction as F
import hashlib
import importlib.util
import json
import math
from pathlib import Path
import platform
import subprocess
import sys
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
LAB = 'labs/110-diffusion-transformer/'
OUT = ROOT / 'research/dit-answers-check-v1.json'
assert not OUT.exists()


def ident(p):
    b = (ROOT / p).read_bytes()
    return {'path': p, 'bytes': len(b), 'sha256': hashlib.sha256(b).hexdigest()}


def record(name, result):
    report['checks'].append({'name': name, 'passed': True, 'result': result})


index = json.loads((ROOT / LAB / 'a-evidence-v1.json').read_bytes())
old = [ident(r['source']['path']) for r in index['records']]
assert old == [r['source'] for r in index['records']]
report = {'started_at': datetime.now(timezone.utc).isoformat(), 'python': platform.python_version(),
          'scope': 'new exercise arithmetic and read-only CLI behavior; not model experiments',
          'sources': [ident(p) for p in [LAB+'a_read_evidence.py', LAB+'a-evidence-v1.json', LAB+'A_GUIDE_V1.md',
                      'research/reading/multimodal-dit-course-candidate.md', 'research/check-dit-answers-v1.py']],
          'checks': [], 'model_runs': 0, 'optimizer_steps': 0, 'GPU_calls': 0,
          'old_numerical_scripts_rerun': False, 'network_calls': 0, 'passed': False}
try:
    x = [[[20*c+4*r+s for s in range(4)] for r in range(4)] for c in range(2)]
    patches = [[x[c][2*i+u][2*j+v] for c in range(2) for u in range(2) for v in range(2)]
               for i in range(2) for j in range(2)]
    assert patches[0] == [0,1,4,5,20,21,24,25] and patches[3] == [10,11,14,15,30,31,34,35]
    restored = [[[None]*4 for _ in range(4)] for _ in range(2)]
    output_vectors = []
    for i in range(2):
        for j in range(2):
            a = [x[c][2*i+u][2*j+v] for u in range(2) for v in range(2) for c in range(2)]
            output_vectors.append(a)
            for u in range(2):
                for v in range(2):
                    for c in range(2):
                        restored[c][2*i+u][2*j+v] = a[(2*u+v)*2+c]
    assert restored == x and output_vectors[0] == [0,20,1,21,4,24,5,25]
    def project(a):
        m0,m1 = sum(a[:4],F(0))/4, sum(a[4:],F(0))/4
        return [m0,m1,F(a[2]+a[3]-a[0]-a[1],2),m1-m0]
    collision = [1,0,3,6,20,21,24,25]
    assert project(collision) == project(patches[0]) == [F(5,2),F(45,2),F(4),F(20)]
    assert output_vectors[0][1] == 20 and x[0][0][1] == 1
    record('exercise1_axis_inverse_and_noninjective_projection', {'patches': patches, 'left_output_uvc': output_vectors[0],
           'wrong_x001':20,'correct_x001':1,'projection':list(map(str,project(collision))),'all_coordinates_restored':True})

    hs = [[1.,3.],[2.,6.]]; normed=[]; means=[]; variances=[]
    for h in hs:
        mu=sum(h)/2; var=sum((a-mu)**2 for a in h)/2
        means.append(mu);variances.append(var);normed.append([(a-mu)/math.sqrt(var) for a in h])
    assert means == [2,4] and variances == [1,4] and normed == [[-1,1],[-1,1]]
    mod = [[(1+s)*z+b for z,s,b in zip(h,[1,-.5],[.25,-1])] for h in normed]
    residual = [[a+g*f for a,g,f in zip(h,[.5,0],[2,-3])] for h in hs]
    assert mod == [[-1.75,-.5],[-1.75,-.5]] and residual == [[2,3],[3,6]]
    def gate_loss(g):return sum(a+g[j]*[2,-3][j] for h in hs for j,a in enumerate(h))
    h = 1e-6; g = [.5,0]; fd=[]
    for j in range(2):
        plus=g.copy();minus=g.copy();plus[j]+=h;minus[j]-=h;fd.append((gate_loss(plus)-gate_loss(minus))/(2*h))
    assert all(abs(a-b)<1e-8 for a,b in zip(fd,[4,-6]))
    record('exercise2_positionwise_LN_broadcast_and_gate_derivative',{'mean':means,'population_variance':variances,
           'modulation':mod,'residual':residual,'gate_gradient':[4,-6],'finite_difference':fd,'scale_gradient':[-2,2],'shift_gradient':[2,2],
           'hand_example_epsilon':0,'real_spec_epsilon_not_removed':True})

    w,g,a,eta=F(0),F(0),F(2),F(1,4);trace=[]
    expected=[(F(-1),F(0),F(0)),(F(-3,4),F(-3,8),F(0)),(F(-2337,4096),F(-861,2048),F(-2583,131072))]
    for i in range(3):
        h=1+g*a;y=w*h;d=y-1;grads=(d*h,d*w*a,d*w*g)
        assert grads==expected[i]
        trace.append({'step':i+1,'w':str(w),'g':str(g),'a':str(a),'y':str(y),'gradients':list(map(str,grads))})
        if i==2:assert (w,g,a,y)==(F(7,16),F(3,32),F(2),F(133,256))
        w,g,a=(v-eta*dv for v,dv in zip((w,g,a),grads))
    point=[7/16,3/32,2.];eps=1e-6
    def loss(p):return .5*(p[0]*(1+p[1]*p[2])-1)**2
    fd=[]
    for j in range(3):
        plus=point.copy();minus=point.copy();plus[j]+=eps;minus[j]-=eps;fd.append((loss(plus)-loss(minus))/(2*eps))
    assert all(abs(v-float(ref))<1e-8 for v,ref in zip(fd,expected[2]))
    record('exercise3_simultaneous_SGD_exact_trace_and_independent_finite_difference',{'trace':trace,'step3_finite_difference':fd,
           'scope':'scalar illustration only; optimizer_steps stays zero'})

    configurations=[('base',2,32,2),('small_patch',1,32,2),('wide',2,64,2),('deep',2,32,4)]
    rows=[];budget=1703936000
    for name,p,d,L in configurations:
        T=(8//p)**2
        qkv=3*T*d*d;output=T*d*d;mlp=8*T*d*d;attention=2*T*T*d
        mac=L*(qkv+output+mlp+attention)
        row={'configuration':name,'T':T,'principal_MACs':mac,'updates':budget//mac,
             'remaining_MACs':budget%mac,'input_parameters':d*(4*p*p)+d,'head_parameters':4*p*p*d+4*p*p,
             'fixed_position_bytes':T*d*4,'one_attention_bytes':4*T*T*4}
        assert row['remaining_MACs']<mac;rows.append(row)
    assert [r['principal_MACs'] for r in rows]==[425984,2097152,1638400,851968]
    assert [r['updates'] for r in rows]==[4000,812,1040,2000]
    assert rows[1]['remaining_MACs']==1048576
    assert [r['input_parameters'] for r in rows]==[544,160,1088,544]
    assert [r['head_parameters'] for r in rows]==[528,132,1040,528]
    assert [r['fixed_position_bytes'] for r in rows]==[2048,8192,4096,2048]
    assert [r['one_attention_bytes'] for r in rows]==[4096,65536,4096,4096]
    record('exercise4_separate_projection_parameters_principal_budget_and_attention',{'rows':rows,'budget':budget,'full_B_model_budget':False,'measured_time':None})

    cond=list(map(F,[1,-2,3,4]));null=list(map(F,[0,1,1,-2]));scale=F(3,2)
    all4=[u+scale*(c-u) for c,u in zip(cond,null)];first3=all4[:3]+cond[3:]
    assert all4==[F(3,2),F(-7,2),F(4),F(7)] and first3[-1]==4
    variances=[math.exp((v+1)/2*math.log(.09)+(1-(v+1)/2)*math.log(.01)) for v in [-1,0,1,3]]
    assert all(math.isclose(x,y,rel_tol=1e-14) for x,y in zip(variances,[.01,.03,.09,.81]))
    ordinary=[round(F(999*i,249)) for i in range(250)];ddim=list(range(0,1000,4))
    assert len(set(ordinary))==len(ddim)==250 and (ordinary[-1],ddim[-1],ordinary[125],ddim[125])==(999,996,502,500)
    rounds=math.ceil(50/(4*8));actual=rounds*4*8;calls=rounds*4*250;branches=actual*250*2
    assert (actual,actual-50,calls,branches)==(64,14,2000,32000)
    record('exercise5_CFG_variance_time_map_and_sampling_units',{'CFG4':list(map(str,all4)),'CFG3':list(map(str,first3)),
           'CFG3_scale0':[0,1,1,4],'variance':variances,'ordinary_last':999,'ddim_last':996,'mapped125':[502,500],
           'actual_images':actual,'extra_images':actual-50,'API_calls':calls,'branch_samples':branches,'source_sampler_executed':False})

    qualities={'decode':str(F(31,32)),'conditional_given_decoded':str(F(28,31)),'successful_delivery':str(F(28,32))}
    rank_totals=[]
    for rank in range(2):
        total=F(0)
        for accumulation in range(4):
            start=(accumulation*2+rank)*3
            total+=sum(F(i+1) for i in range(start,start+3))/12
        rank_totals.append(total)
    correct=sum(rank_totals)/2;wrong=correct/2
    assert correct==F(25,2) and wrong==F(25,4)
    attempts=2;successful=optimizer=ema=1;scaler_updates=2
    distance=4*10000*50000;assert distance==2000000000
    record('exercise6_audit_denominators_gradient_scale_and_retry_clocks',{'quality_fractions':qualities,
           'correct_scalar_fixture_gradient':str(correct),'wrong_extra_division':str(wrong),
           'given_retry_fixture':{'attempts':attempts,'successful':successful,'optimizer':optimizer,'EMA':ema,'scaler_updates':scaler_updates},
           'one_PR_distance_buffer_bytes':distance,'GradScaler_or_DDP_executed':False,'peak_memory_or_cost_measured':False})

    def cli(args):
        return subprocess.run([sys.executable,'-X','utf8',str(ROOT/LAB/'a_read_evidence.py'),*args],
                              cwd=ROOT,capture_output=True,text=True,encoding='utf-8',timeout=30)
    modes=[[],['--group','foundations'],['--group','foundations','--case','1'],['--group','components'],
           ['--group','gradient-cfg'],['--group','components','--case','10']]
    summaries=[]
    for args in modes:
        r=cli(args);assert r.returncode==0,(args,r.stderr);d=json.loads(r.stdout)
        assert d['verified_report_files']==5 and d['saved_completed_checks']==35 and d['saved_failures']==1
        assert d['all_saved_reports_passed'] is False
        assert d['new_numerical_checks']==d['models_run']==d['files_written']==0
        if d.get('group')=='components':
            assert d['saved_report_passed'] is False and len(d['saved_failures_detail'])==1
            assert 'Float and Double' in d['saved_failures_detail'][0]['error']
        if d.get('case_number')==10:assert d['saved_case']['passed'] is True
        if d.get('group')=='gradient-cfg':assert d['saved_report_passed'] is True and 'previous_failure' in d
        summaries.append({'arguments':args,'exit_code':r.returncode,'saved_report_passed':d.get('saved_report_passed')})
    record('reader_six_successful_modes_preserve_failed_report_and_completed_cases',{'modes':summaries,'old_numeric_runs':0})
    bad=[['--case','1'],['--group','unknown'],['--group','components','--case','0'],
         ['--group','components','--case','11'],['--execute']]
    failures=[]
    for args in bad:
        r=cli(args);assert r.returncode==2 and not r.stdout and 'error:' in r.stderr
        failures.append({'arguments':args,'exit_code':r.returncode})
    record('reader_rejects_five_invalid_requests',{'cases':failures})

    spec=importlib.util.spec_from_file_location('lab110_reader',ROOT/LAB/'a_read_evidence.py')
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    tampered=json.loads(json.dumps(index));tampered['records'][0]['source']['sha256']='0'*64
    original_read=Path.read_bytes
    def fake_read(p):
        return json.dumps(tampered).encode('utf-8') if p==module.INDEX else original_read(p)
    with patch.object(Path,'read_bytes',fake_read):
        try:module.load_evidence()
        except ValueError as e:assert 'Evidence identity changed' in str(e)
        else:raise AssertionError('Tampered identity was accepted')
    assert old==[ident(r['source']['path']) for r in index['records']]
    assert 'torch' not in sys.modules
    record('reader_identity_mismatch_refused_without_modifying_frozen_reports',{'identity_error_expected':True,'old_reports_unchanged':5,'filesystem_tampering':False})
    report['passed']=True
except Exception as exc:
    report['failure']={'type':type(exc).__name__,'message':str(exc)}
    raise
finally:
    report['finished_at']=datetime.now(timezone.utc).isoformat()
    report['check_count']=len(report['checks'])
    OUT.write_bytes((json.dumps(report,ensure_ascii=False,indent=2,allow_nan=False)+'\n').encode('utf-8'))
    print(json.dumps({'passed':report['passed'],'checks':len(report['checks']),'report':str(OUT)},ensure_ascii=False))
