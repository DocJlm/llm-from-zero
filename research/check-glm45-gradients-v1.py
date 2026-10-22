"""Independent analytic and finite-difference checks plus outside-workspace CLI checks."""
from pathlib import Path
import hashlib, json, math, shutil, subprocess, sys, tempfile
R=Path(__file__).resolve().parents[1]; L=R/'labs/129-glm45-reward-gradients'; O=R/'research/glm45-primary-v1/gradient-check-v1'
O.mkdir(exist_ok=False)
shutil.copyfile(__file__,O/Path(__file__).name)
read=lambda p:json.loads(p.read_bytes())
write=lambda p,v:p.write_bytes((json.dumps(v,ensure_ascii=False,indent=2)+'\n').encode('utf-8'))
sha=lambda b:hashlib.sha256(b).hexdigest()
case=read(L/'case-v1.json'); by_id={r['id']:r for r in case['cases']}
def independently_check(report):
    checked=[]
    for row in report['rows']:
        traces=by_id[row['case']]['trajectories']; k=len(traces)
        reward_mean=math.fsum(t['reward'] for t in traces)/k
        flat=[]
        for trace in traces:
            selected=[s for s in trace['steps'] if s['role']=='generated' or row['include_environment_negative_control']]
            for s in selected:
                coefficient=(trace['reward']-reward_mean)
                if row['reduction']=='sequence':coefficient/=k*len(selected)
                flat.append((s['feature'],s['action'],coefficient))
        if row['reduction']=='token':flat=[(f,a,c/len(flat)) for f,a,c in flat]
        def value(theta):
            # Scalar softplus written with math, not imported from the experiment.
            return math.fsum(c*(a*theta*f-max(theta*f,0)-math.log1p(math.exp(-abs(theta*f)))) for f,a,c in flat)
        theta=row['theta_before']
        analytic=math.fsum(c*f*(a-1/(1+math.exp(-theta*f))) for f,a,c in flat)
        h=1e-5; finite=(value(theta+h)-value(theta-h))/(2*h)
        assert abs(analytic-row['autograd_gradient'])<1e-12,row
        assert abs(analytic-finite)<2e-9,(row,analytic,finite)
        assert abs(value(theta)-row['objective_before'])<1e-12
        assert abs(theta+row['step_size']*analytic-row['theta_after'])<1e-12
        assert abs(value(row['theta_after'])-row['objective_after'])<1e-12
        assert abs(row['literal_centered_reward_mean'])<1e-15
        assert row['literal_expression_has_theta_dependency'] is False
        checked.append({'case':row['case'],'reduction':row['reduction'],
                        'environment_negative_control':row['include_environment_negative_control'],
                        'analytic_gradient':analytic,'finite_difference_gradient':finite,
                        'autograd_gradient':row['autograd_gradient']})
    assert report['backward_calls']==report['scalar_gradient_ascent_updates']==len(checked)==14
    assert report['language_model_updates']==report['sampled_responses']==report['gpu_runs']==report['weights_downloaded']==0
    return checked
canonical=read(L/'results/cpu-v1/report.json')
reference=independently_check(canonical)
gold={('length_conflict','sequence',False):1/8,('length_conflict','token',False):-1/16,
      ('equal_length','sequence',False):1/8,('equal_length','token',False):1/8,
      ('environment_padding','sequence',True):-31/56,('environment_padding','token',True):-1/2}
for row in reference:
    key=(row['case'],row['reduction'],row['environment_negative_control'])
    if key in gold:assert abs(row['autograd_gradient']-gold[key])<1e-15
    if row['case'] in ['all_zero','all_one']:assert row['autograd_gradient']==0
for mode in ['sequence','token']:
    find=lambda cid:next(x for x in canonical['rows'] if x['case']==cid and x['reduction']==mode and not x['include_environment_negative_control'])
    a,b=find('length_conflict'),find('environment_padding')
    for key in ['autograd_gradient','objective_before','objective_after','theta_after']:assert a[key]==b[key]
    assert find('rewards_swapped')['autograd_gradient']==-a['autograd_gradient']
original={p.relative_to(L).as_posix():sha(p.read_bytes()) for p in L.rglob('*') if p.is_file()}
temp_parent=Path(tempfile.gettempdir()).resolve(); temporary=Path(tempfile.mkdtemp(prefix='glm45-梯度-',dir=temp_parent)).resolve()
assert temporary.is_relative_to(temp_parent) and temporary.name.startswith('glm45-梯度-')
successes=[];refusals=[]
try:
    worker=temporary/'带空格的实验';worker.mkdir()
    for name in ['run.py','case-v1.json']:shutil.copyfile(L/name,worker/name)
    for label,theta in [('canonical',0),('shifted',0.4)]:
        output=worker/label
        command=[sys.executable,'-B','-X','utf8',str(worker/'run.py'),'--out',str(output),'--theta',str(theta)]
        p=subprocess.run(command,cwd=temporary,capture_output=True,timeout=90)
        (O/f'{label}.stdout.bin').write_bytes(p.stdout);(O/f'{label}.stderr.bin').write_bytes(p.stderr)
        assert p.returncode==0,(label,p.stderr.decode('utf-8',errors='replace'))
        report=read(output/'report.json'); checks=independently_check(report)
        if theta==0:assert report['rows']==canonical['rows']
        write(O/f'{label}-report.json',report);write(O/f'{label}-independent.json',checks)
        successes.append({'label':label,'exit_code':p.returncode,'rows_checked':len(checks),'theta':theta})
    preserved=sha((worker/'canonical/report.json').read_bytes())
    bads=[('existing',['--out',str(worker/'canonical')],None),
          ('theta-nan',['--theta','nan'],None),('theta-infinity',['--theta','inf'],None),
          ('theta-range',['--theta','9'],None),('zero-step',['--step','0'],None),('large-step',['--step','.3'],None)]
    def modified(fn):
        copy=json.loads(json.dumps(case));fn(copy);return copy
    bads += [('no-generated',[],modified(lambda c:c['cases'][0]['trajectories'][0].update(steps=[{'feature':1,'action':1,'role':'environment'}]))),
             ('boolean-action',[],modified(lambda c:c['cases'][0]['trajectories'][0]['steps'][0].update(action=True))),
             ('bad-reward',[],modified(lambda c:c['cases'][0]['trajectories'][0].update(reward=2))),
             ('duplicate-id',[],modified(lambda c:c['cases'][1].update(id=c['cases'][0]['id']))),
             ('bad-role',[],modified(lambda c:c['cases'][0]['trajectories'][0]['steps'][0].update(role='toolish'))),
             ('bad-feature',[],modified(lambda c:c['cases'][0]['trajectories'][0]['steps'][0].update(feature=17)))]
    for label,arguments,fixture in bads:
        output=worker/f'refused-{label}'
        command=[sys.executable,'-B','-X','utf8',str(worker/'run.py'),'--out',str(output),*arguments]
        if fixture is not None:
            f=worker/f'{label}.json';write(f,fixture);command.extend(['--case',str(f)])
        p=subprocess.run(command,cwd=temporary,capture_output=True,timeout=90)
        assert p.returncode==2 and not output.exists() and b'Traceback' not in p.stderr,(label,p.returncode,p.stderr)
        (O/f'refused-{label}.stderr.bin').write_bytes(p.stderr)
        refusals.append({'label':label,'exit_code':p.returncode,'output_created':False})
    assert sha((worker/'canonical/report.json').read_bytes())==preserved
finally:
    # Only this just-created absolute temporary directory is removed.
    assert temporary.is_relative_to(temp_parent) and temporary.name.startswith('glm45-梯度-')
    shutil.rmtree(temporary)
assert original=={p.relative_to(L).as_posix():sha(p.read_bytes()) for p in L.rglob('*') if p.is_file()}
write(O/'reference.json',reference)
report={'passed':True,'scope':'scalar analytic/finite-difference/autograd and CLI contracts, not model training',
        'canonical_rows':14,'outside_successes':successes,'outside_expected_refusals':refusals,
        'actual_successful_CLI_runs_including_canonical':3,'total_backward_calls':42,'total_scalar_updates':42,
        'language_model_updates':0,'tokenizer_runs':0,'gpu_runs':0,'temporary_directory_removed':not temporary.exists(),
        'scientific_files_unchanged':original,'analytic_tolerance':1e-12,'finite_difference_tolerance':2e-9}
write(O/'report.json',report)
print(json.dumps({k:v for k,v in report.items() if k not in ['scientific_files_unchanged','outside_expected_refusals']},ensure_ascii=False))
