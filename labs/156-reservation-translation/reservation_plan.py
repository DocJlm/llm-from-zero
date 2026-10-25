"""Budget plans are explicit proposals. Building one never launches training."""
from pathlib import Path
import hashlib,json,subprocess,sys
import torch
from reservation_model import Translator,architecture
from reservation_train import SOURCE_FILES

HERE=Path(__file__).resolve().parent
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def build_plan(out):
    out=Path(out);out.mkdir(parents=True,exist_ok=False)
    vocabulary=json.loads((HERE/'prepared-v2/full/vocabulary.json').read_text('utf8'))
    stats={}
    for kind in ['teacher','student']:
        with torch.random.fork_rng(devices=[]):model=Translator(architecture(kind,len(vocabulary['tokens'])))
        p=sum(v.numel() for v in model.parameters());c=model.config
        attention_elements=2*c['heads']*c['layers']*(192*192+128*128+192*128)
        stats[kind]={'parameters':p,'FP32_parameter_bytes':4*p,'FP32_parameters_grad_Adam_moments_best_copy_bytes':20*p,
                     'microbatch2_attention_score_elements_formula':attention_elements,'attention_score_float_bytes_formula':4*attention_elements,
                     'not_peak_memory':True,'excluded':'other activations, backward workspace, allocator, Python/runtime, input buffers; frozen teacher adds its parameter bytes'}
    runroot='runs/'+out.name;commands=[]
    for seed in [17,29,43]:
        for mode in ['teacher','sft','doff','don']:
            steps=2000 if mode=='teacher' else 1000;warmup=100 if mode=='teacher' else 50
            argv=['train_cli.py','--mode',mode,'--data','data-v2/full','--vocabulary','prepared-v2/full/vocabulary.json',
                  '--out',runroot+'/'+mode+'-seed'+str(seed),'--steps',str(steps),'--batch-size','32','--microbatch','2',
                  '--eval-batch-size','8','--eval-every',str(warmup),'--warmup',str(warmup),'--rollout-tokens','127','--seed',str(seed)]
            if mode in {'doff','don'}:argv+=['--teacher',runroot+'/teacher-seed'+str(seed)+'/model.pt']
            commands.append({'name':mode+'-seed'+str(seed),'mode':mode,'seed':seed,'steps':steps,'argv':argv,
                             'depends_on':[] if mode not in {'doff','don'} else ['teacher-seed'+str(seed)],
                             'teacher_validation_joint_gate':.9 if mode in {'doff','don'} else None})
    files=['data-v2/full/'+split+'/'+name for split,names in [('train',['inputs.jsonl','targets.jsonl']),('validation',['inputs.jsonl','truth.jsonl'])] for name in names]
    files+=['prepared-v2/full/vocabulary.json']
    plan={'version':'reservation-cpu-budget-1','executed':False,'default_action':'plan only','seeds':[17,29,43],
          'CPU_FP32_executable':True,'global_batch':32,'microbatch':2,'validation_batch':8,'rollout_tokens':127,
          'commands':commands,'planned_updates_executable_modes':sum(c['steps'] for c in commands),
          'pending_F':{'implemented':False,'planned_steps_per_seed':1000,'seeds':[17,29,43],'candidates':4,'input_budget':'must measure before fixing'},
          'files':{p:sha(HERE/p) for p in files},'sources':{p:sha(HERE/p) for p in SOURCE_FILES+['reservation_plan.py','plan_cli.py']},
          'memory_components_only':stats,'timing_estimate_seconds':None,'hardware_cost':None,
          'GPU_design':{'runtime_implemented':False,'devices':[1,2,4],'global_batch':32,'precision':['FP32 baseline','BF16 after explicit checks'],
                        'requirements':['DDP sums gradients using global valid target count','disjoint evaluation inputs; no duplicate padding rows in denominator',
                                        'rank0 selects checkpoint from complete validation','checkpoint all rank RNG/sampler states; reject changed world size',
                                        'measure communication, compute, peak memory and end-to-end time separately'],
                        'default_cloud_purchase':False},
          'execution_note':'--execute is required; optional --until keeps the planned total budget fixed. No weak-teacher diagnostic override in this full plan.'}
    (out/'plan.json').write_text(json.dumps(plan,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n');return plan

def execute_plan(plan_path,name,execute=False,until=None,resume=False):
    plan=json.loads(Path(plan_path).read_text('utf8'))
    if plan['version']!='reservation-cpu-budget-1':raise ValueError('unknown plan version')
    for p,digest in {**plan['files'],**plan['sources']}.items():
        if sha(HERE/p)!=digest:raise ValueError('plan source/data changed: '+p)
    matches=[c for c in plan['commands'] if c['name']==name]
    if len(matches)!=1:raise ValueError('unknown planned run')
    run=matches[0];argv=[sys.executable,'-B','-X','utf8',*run['argv']]
    if until is not None:
        if type(until) is not int or not 0<until<=run['steps']:raise ValueError('invalid stop step')
        argv+=['--until',str(until)]
    if resume:argv+=['--resume']
    if not execute:return {'executed':False,'argv':argv,'cwd':str(HERE),'planned_total_steps':run['steps']}
    process=subprocess.run(argv,cwd=HERE)
    if process.returncode:raise RuntimeError('planned training exited '+str(process.returncode))
    return {'executed':True,'exit_code':process.returncode,'planned_total_steps':run['steps']}
