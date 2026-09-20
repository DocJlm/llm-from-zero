"""Run the fixed six updates, then replay step two in three fresh processes."""
from pathlib import Path
import argparse,hashlib,json,platform,subprocess,sys
import torch
import policy

HERE=Path(__file__).resolve().parent
FIXTURE=HERE/'fixture.json'
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def load(path):return json.loads(path.read_text(encoding='utf8'))
def write(path,value):
    with path.open('x',encoding='utf8',newline='\n') as f:
        json.dump(value,f,ensure_ascii=False,indent=2,allow_nan=False);f.write('\n')
def identities():
    return {name:sha(HERE/name) for name in ('fixture.json','policy.py','oracle.py','checks.py','run_lab.py')}
def software():return {'python':platform.python_version(),'torch':torch.__version__,'device':'cpu','dtype':'float64','threads':1}
def checkpoint(fixture,variant,step):
    return {'variant':variant,'completed_steps':1,'logits':step['after_logits'],'learning_rate':fixture['learning_rate'],
            'next_tape_round':1,'sgd_momentum_state':None,'rng_state':None,
            'rng_explanation':'Manual fixed input table; no RNG is used.',
            'identities':identities(),'software':software()}
def restore(checkpoint_path,fixture):
    ck=load(checkpoint_path)
    if ck['identities']!=identities():raise ValueError('Fixture/code identity mismatch')
    if ck['software']!=software():raise ValueError('Software mismatch for exact resume check')
    if ck['variant'] not in fixture['variants']:raise ValueError('Unknown recipe')
    if ck['completed_steps']!=1 or ck['next_tape_round']!=1:raise ValueError('Only the predeclared one-step checkpoint is accepted')
    if ck['learning_rate']!=fixture['learning_rate']:raise ValueError('Learning rate mismatch')
    return ck,policy.parameter(ck['logits'])

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--output-dir',type=Path)
    parser.add_argument('--resume',type=Path);parser.add_argument('--resume-output',type=Path)
    args=parser.parse_args();fixture=load(FIXTURE);torch.set_num_threads(fixture['threads'])
    if args.resume:
        if not args.resume_output:parser.error('--resume requires --resume-output')
        ck,logits=restore(args.resume.resolve(),fixture)
        step=policy.take_step(logits,fixture,ck['variant'],1)
        write(args.resume_output.resolve(),{'variant':ck['variant'],'software':software(),'step':step})
        print(json.dumps({'resume':ck['variant'],'status':'saved'}));return
    if not args.output_dir:parser.error('--output-dir is required for a formal run')
    dest=args.output_dir.resolve();dest.mkdir(parents=True,exist_ok=False)
    report={'kind':'three_logit_probability_tree_not_language_model_training','fixture_id':fixture['id'],
            'sampling_provenance':fixture['uniform_provenance'],'formal_optimizer_steps':6,
            'resume_replay_steps':3,'software':software(),'identities':identities(),'variants':{}}
    resumed={}
    for variant in fixture['variants']:
        logits=policy.parameter(policy.initial_logits(fixture));steps=[]
        for round_index in range(fixture['steps']):
            step=policy.take_step(logits,fixture,variant,round_index);steps.append(step)
            if round_index==0:write(dest/f'{variant}-step1.json',checkpoint(fixture,variant,step))
        report['variants'][variant]=steps
        resume_path=dest/f'{variant}-resumed.json'
        subprocess.run([sys.executable,'-B','-X','utf8',str(Path(__file__).resolve()),'--resume',str(dest/f'{variant}-step1.json'),
                        '--resume-output',str(resume_path)],check=True,cwd=HERE,capture_output=True,text=True)
        resumed[variant]=load(resume_path)
    from checks import check_report
    report['verification']=check_report(report,fixture,resumed)
    write(dest/'report.json',report)
    print(json.dumps({'report':str(dest/'report.json'),'sha256':sha(dest/'report.json'),
                      'formal_optimizer_steps':6,'checks':report['verification']['count'],
                      'max_difference_error':report['verification']['finite_difference_max_absolute_error']},ensure_ascii=False))
if __name__=='__main__':main()
