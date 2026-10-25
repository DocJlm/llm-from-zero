import argparse,json
from reservation_plan import build_plan,execute_plan
if __name__=='__main__':
    p=argparse.ArgumentParser();s=p.add_subparsers(dest='command',required=True)
    build=s.add_parser('build');build.add_argument('--out',required=True)
    run=s.add_parser('run');run.add_argument('--plan',required=True);run.add_argument('--name',required=True);run.add_argument('--execute',action='store_true');run.add_argument('--until',type=int);run.add_argument('--resume',action='store_true')
    a=p.parse_args();result=build_plan(a.out) if a.command=='build' else execute_plan(a.plan,a.name,a.execute,a.until,a.resume)
    if a.command=='build':print(json.dumps({'executed':False,'commands':len(result['commands']),'planned_updates':result['planned_updates_executable_modes'],'memory_components':result['memory_components_only']},ensure_ascii=False))
    else:print(json.dumps(result,ensure_ascii=False))
