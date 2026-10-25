import argparse,json
from prefix_queue import run_queue,relocate

if __name__=='__main__':
    p=argparse.ArgumentParser();sub=p.add_subparsers(dest='command',required=True)
    run=sub.add_parser('run');run.add_argument('--model',required=True);run.add_argument('--requests',required=True);run.add_argument('--out',required=True);run.add_argument('--max-transactions',type=int);run.add_argument('--fault-after-response',action='store_true')
    move=sub.add_parser('relocate');move.add_argument('--model',required=True);move.add_argument('--old-requests',required=True);move.add_argument('--new-requests',required=True);move.add_argument('--old-out',required=True);move.add_argument('--new-out',required=True)
    a=p.parse_args()
    if a.command=='run':result=run_queue(a.model,a.requests,a.out,a.max_transactions,a.fault_after_response)
    else:result=relocate(a.old_out,a.old_requests,a.new_requests,a.model,a.new_out)
    print(json.dumps(result,ensure_ascii=False,indent=2))
