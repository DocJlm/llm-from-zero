from pathlib import Path
import argparse,copy,hashlib,json,runpy,sys
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;L=R/'labs/158-two-counter';sys.path.insert(0,str(L))
from counter_io import digest,write_json
plan=json.loads((L/'full-plan-v1/plan.json').read_text(encoding='utf8'))
assert plan['command_count']==11 and plan['seeds']==[17,29,43] and digest(plan['locks'])==plan['plan_signature']
for k,v in plan['locks']['sources'].items():assert hashlib.sha256((L/k).read_bytes()).hexdigest()==v,k
for k,v in plan['locks']['data_files'].items():assert hashlib.sha256((L/k).read_bytes()).hexdigest()==v,k
for k,v in plan['locks']['configs'].items():assert hashlib.sha256((L/'configs'/k).read_bytes()).hexdigest()==v,k
class Parsed(Exception):
    def __init__(self,value):self.value=value
original=argparse.ArgumentParser.parse_args
def intercept(self,*args,**kwargs):raise Parsed(vars(original(self,*args,**kwargs)))
checked=[]
for job in plan['commands']:
    args=job['argv'];script=args[2];assert args[:2]==['python','-B'] and (R/script).exists()
    previous=sys.argv[:];sys.argv=[script,*args[3:]];argparse.ArgumentParser.parse_args=intercept
    try:runpy.run_path(str(R/script),run_name='__main__')
    except Parsed as caught:checked.append({'kind':job['kind'],'seed':job.get('seed'),'parsed':caught.value})
    else:raise AssertionError('planned command executed past parse')
    finally:sys.argv=previous;argparse.ArgumentParser.parse_args=original
assert len(checked)==11 and not (L/'full-runs-v1').exists() and not (L/'full-queues-v1').exists()
write_json(D/'plan-check.json',{'passed':True,'commands_parsed_without_execution':checked,'full_training_started':False,'full_completed_seeds':[],'sources_locked':len(plan['locks']['sources']),'data_files_locked':len(plan['locks']['data_files']),'configs_locked':3,'neural_calls':0})
print({'planned_commands_parsed':11,'full_training_executed':False,'new_model_calls':0})
