"""Check scalar mechanisms analytically and exercise portable CLI evidence."""
from pathlib import Path
import hashlib,importlib.util,json,math,shutil,subprocess,sys,tempfile
R=Path(__file__).resolve().parents[1];O=R/'research/glm130b-primary-v1/gradient-check-v1';O.mkdir(exist_ok=False)
(O/Path(__file__).name).write_bytes(Path(__file__).read_bytes())
L=R/'labs/127-glm130b-gradient-shrink';read=lambda p:json.loads(p.read_text(encoding='utf-8'))
sha=lambda b:hashlib.sha256(b).hexdigest()
def close(a,b):assert math.isclose(a,b,rel_tol=1e-10,abs_tol=1e-12),(a,b)
baseline=read(L/'results/cpu-v2/report.json');old=read(L/'results/cpu-v1/report.json')
assert {k:v for k,v in old.items() if k!='sources'}=={k:v for k,v in baseline.items() if k!='sources'}
assert old['sources'][1]['sha256']!=baseline['sources'][1]['sha256']
for p in ['case-v1.json','inspect_gradient.py']:
 assert sha((L/p).read_bytes())==next(x['sha256'] for x in baseline['sources'] if x['name']==p)
for row in baseline['gradients']:
 if row['mode']=='baseline':expected=[6,12.5,15,10]
 elif row['mode']=='egs':expected=[6,12.5,1.5,10]
 else:expected=[.6,.08,-.12,-.08]
 for k,v in zip(['output','loss','embedding_gradient','projection_gradient'],expected):close(row[k],v)
for row,value in zip(baseline['shared_output_path'],[12,6.6]):close(row['shared_parameter_gradient'],value)
for row in baseline['global_clipping']:
 n=math.hypot(*row['before']);close(row['norm_before'],n)
 for actual,gradient in zip(row['after'],row['before']):close(actual,gradient/(n+1e-6))
assert baseline['global_clipping'][1]['after'][1]>baseline['global_clipping'][0]['after'][1]
for row in baseline['first_steps']:
 for i in range(2):
  lr=.01*(row['embedding_lr_factor'] if i==0 else 1);g=row['gradient'][i]
  expected=lr*g if row['optimizer']=='SGD' else lr*g/(abs(g)+1e-8)+lr*row['weight_decay']*row['before'][i]
  close(row['delta'][i],expected)
assert len({x['shared_first_step_state_sha256'] for x in baseline['after_shared_history']})==1
# Independently advance the scalar Adam moments from a shared prefix state.
for row in baseline['after_shared_history']:
 e,w=row['shared_first_step_state']['parameters'];residual=e*w-1
 g=[residual*w*(.1 if row['second_step_mode']=='egs' else 1),residual*e]
 for i in range(2):
  state=row['shared_first_step_state']['moments'][i];m=.9*state['exp_avg']+.1*g[i];v=.95*state['exp_avg_sq']+.05*g[i]**2
  lr=.01*(row['second_step_embedding_lr_factor'] if i==0 else 1)
  close(row['second_delta'][i],lr*(m/(1-.9**2))/(math.sqrt(v/(1-.95**2))+1e-8))
for row in baseline['overflow_negative_control']:
 assert row['output']==1000 and row['fp32_loss']==499000.5
 if row['dtype']=='torch.float16':assert row['gradient_arriving_at_shrink']==row['embedding_gradient']=='inf'
 else:close(row['embedding_gradient'],99900*row['alpha'])
assert baseline['operations']=={'backward_calls':24,'scalar_optimizer_steps':13,'pretrained_models_loaded':0,'gpu_runs':0}

parent=Path(tempfile.gettempdir()).resolve();temporary=Path(tempfile.mkdtemp(prefix='llm-glm130b-')).resolve()
assert temporary.is_relative_to(parent) and temporary!=parent
work=temporary/'中文练习';work.mkdir();runs=[]
try:
 for name in ['case-v1.json','inspect_gradient.py']:(work/name).write_bytes((L/name).read_bytes())
 def run(label,args,expected=0):
  r=subprocess.run([sys.executable,'-B','-X','utf8',str(work/'inspect_gradient.py'),*args],cwd=temporary,capture_output=True,text=True,encoding='utf-8',timeout=60)
  runs.append({'label':label,'exit_code':r.returncode,'stdout':r.stdout,'stderr':r.stderr});assert r.returncode==expected,runs[-1]
 run('default',['--out','default'])
 result=read(temporary/'default/report.json');assert result==baseline
 (O/'outside-default-report.json').write_bytes((temporary/'default/report.json').read_bytes())
 identity=sha((temporary/'default/report.json').read_bytes());run('existing-output-refused',['--out','default'],2);assert sha((temporary/'default/report.json').read_bytes())==identity
 zero=read(work/'case-v1.json');zero['alpha']=0
 (work/'alpha-zero.json').write_bytes((json.dumps(zero,indent=2)+'\n').encode('utf-8'))
 run('alpha-zero',['--case',str(work/'alpha-zero.json'),'--out','zero'])
 zr=read(temporary/'zero/report.json');assert zr['gradients'][1]['embedding_gradient']==0 and zr['shared_output_path'][1]['shared_parameter_gradient']==6
 assert zr['overflow_negative_control'][1]['embedding_gradient']=='nan'
 assert zr['after_shared_history'][1]['second_delta'][0]>0
 (O/'outside-alpha-zero-report.json').write_bytes((temporary/'zero/report.json').read_bytes())
 for label,change in [('boolean',{'alpha':True}),('out-of-range',{'alpha':1.1}),('zero-epsilon',{'adam_epsilon':0}),('huge-integer',{'embedding':10**400}),('missing-key',None)]:
  case=read(work/'case-v1.json')
  if change is None:case.pop('target')
  else:case.update(change)
  p=work/(label+'.json');p.write_text(json.dumps(case),encoding='utf-8')
  run(label,['--case',str(p),'--out',label],2);assert not (temporary/label).exists()
 for label,text in [('duplicate','{"schema": "a", "schema": "b"}'),('nan','{"alpha":NaN}')]:
  p=work/(label+'.json');p.write_text(text,encoding='utf-8');run(label,['--case',str(p),'--out',label],2);assert not (temporary/label).exists()
 collision=work/'Report.JSON';collision.write_bytes((work/'case-v1.json').read_bytes())
 run('reserved-output-name',['--case',str(collision),'--out','collision'],2);assert not (temporary/'collision').exists()
finally:
 resolved=temporary.resolve();assert resolved==temporary and resolved.is_relative_to(parent) and resolved.name.startswith('llm-glm130b-')
 shutil.rmtree(resolved)
report={'passed':True,'scope':'actual scalar autograd, independent analytic optimizer checks, CLI input identities; not model stability proof',
 'canonical_backward_calls':24,'canonical_scalar_optimizer_steps':13,'outside_successful_runs':2,'expected_refusals':9,
 'v1_v2_numerical_results_equal':True,'temporary_cleaned':not temporary.exists(),'cli_runs':runs,'models_loaded':0,'gpu_runs':0}
assert sum(x['exit_code']!=0 for x in runs)==9
(O/'report.json').write_bytes((json.dumps(report,ensure_ascii=False,indent=2)+'\n').encode('utf-8'));print(json.dumps({k:v for k,v in report.items() if k!='cli_runs'}))
