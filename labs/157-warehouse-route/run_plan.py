"""Locked full-CPU command plan. Creating a plan does not execute its commands."""
from pathlib import Path
import argparse,hashlib,json
from route_io import write_json

HERE=Path(__file__).resolve().parent
def hash_file(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def create_plan(out):
    configs=sorted((HERE/'configs').glob('full-*.json'));jobs=[]
    sources=['neural_model.py','neural_objectives.py','neural_state.py','neural_infer.py','neural_train.py',
             'neural_train_cli.py','route_io.py','finite_routes.py','independent_score.py','score_cli.py','run_plan.py']
    for p in sorted(configs,key=lambda p:('ppo' in p.stem,p.stem)):
        c=json.loads(p.read_text(encoding='utf8'));name=p.stem;output='runs/full-v1/'+name
        command=['python','-B','neural_train_cli.py','--config',p.relative_to(HERE).as_posix(),'--out',output,'--until',str(c['total_steps'])]
        depends=[]
        if c['mode']=='ppo':
            dependency='full-sft-seed'+str(c['seed']);depends=[dependency]
            command+=['--initial','runs/full-v1/'+dependency+'/model.pt']
        commands=[command]
        for split in ['test','length_ood','structure_ood']:
            inputs='data-v1/full/'+split+'/inputs.jsonl';result='results/full-v1/'+name+'/'+split
            commands.append(['python','-B','neural_infer.py','--model',output+'/model.pt','--inputs',inputs,'--out',result])
            commands.append(['python','-B','score_cli.py','--inputs',inputs,'--responses',result+'/responses.jsonl','--out',result+'/strict-score.json'])
        jobs.append({'id':name,'seed':c['seed'],'config':p.relative_to(HERE).as_posix(),'config_sha256':hash_file(p),
                     'depends_on':depends,'commands':commands,'executed_by_plan_creation':False})
    if len(jobs)!=21 or sum(len(x['commands']) for x in jobs)!=147:raise ValueError('expected complete 21-job plan')
    plan={'format':'warehouse-full-cpu-plan-v1','working_directory':'labs/157-warehouse-route','jobs':jobs,
          'sources':{name:hash_file(HERE/name) for name in sources},
          'data':{p.relative_to(HERE).as_posix():hash_file(p) for p in sorted((HERE/'data-v1/full').rglob('*.jsonl'))},
          'total_jobs':21,'total_commands':147,'training_executed':False,'full_three_seed_result':None,
          'hardware_scope':'CPU FP32; single-GPU/DDP remain a separately documented design',
          'resume_rule':'Use same config, source, data and initializer; --until is only the stop cursor, never a new total budget.'}
    write_json(out,plan);return plan


def verify_plan(plan):
    for n,h in plan['sources'].items():
        if hash_file(HERE/n)!=h:raise ValueError('plan source changed: '+n)
    for n,h in plan['data'].items():
        if hash_file(HERE/n)!=h:raise ValueError('plan data changed: '+n)
    ids={x['id'] for x in plan['jobs']}
    for job in plan['jobs']:
        if hash_file(HERE/job['config'])!=job['config_sha256'] or not set(job['depends_on'])<=ids:raise ValueError('plan configuration/dependency changed')
    return True


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--out');p.add_argument('--verify');a=p.parse_args()
    if bool(a.out)==bool(a.verify):p.error('choose --out or --verify')
    if a.verify:print(verify_plan(json.loads(Path(a.verify).read_text(encoding='utf8'))))
    else:print({'jobs':create_plan(a.out)['total_jobs'],'training_executed':False})
