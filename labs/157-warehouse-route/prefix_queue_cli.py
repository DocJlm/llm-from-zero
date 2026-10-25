import argparse,json
from prefix_queue import run_queue
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--policies',required=True);p.add_argument('--inputs',required=True);p.add_argument('--out',required=True)
    p.add_argument('--max-events',type=int);p.add_argument('--fault-event',type=int)
    a=p.parse_args();print(json.dumps(run_queue(a.policies,a.inputs,a.out,a.max_events,a.fault_event),ensure_ascii=False))
