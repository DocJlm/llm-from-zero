import argparse
import json
from pathlib import Path

def main():
    p=argparse.ArgumentParser(description='Lab154 v2 reproducible run protocol')
    sub=p.add_subparsers(dest='command',required=True)
    c=sub.add_parser('config');c.add_argument('--profile',choices=['diagnostic','cpu','gpu'],required=True);c.add_argument('--variant',choices=['shared','no_consistency','single_view','independent_views'],required=True)
    c.add_argument('--seed',type=int,default=17);c.add_argument('--world-size',type=int,default=1);c.add_argument('--micro-batch',type=int);c.add_argument('--precision',choices=['fp32','bf16'],default='fp32');c.add_argument('--output',required=True)
    t=sub.add_parser('train');t.add_argument('--data',required=True);t.add_argument('--config',required=True);t.add_argument('--output',required=True);t.add_argument('--resume');t.add_argument('--stop-after',type=int)
    e=sub.add_parser('export');e.add_argument('--checkpoint',required=True);e.add_argument('--output',required=True)
    i=sub.add_parser('predict');i.add_argument('--input',required=True);i.add_argument('--weights',required=True);i.add_argument('--output',required=True);i.add_argument('--resolution',type=int,default=64);i.add_argument('--chunk-size',type=int,default=4096);i.add_argument('--max-chunks',type=int);i.add_argument('--device',default='cpu')
    g=sub.add_parser('grade');g.add_argument('--first',required=True);g.add_argument('--second',required=True);g.add_argument('--truth',required=True);g.add_argument('--object-id',required=True);g.add_argument('--kind',choices=['field','views'],required=True);g.add_argument('--output',required=True)
    q=sub.add_parser('evaluate');q.add_argument('--data',required=True);q.add_argument('--weights',required=True);q.add_argument('--output',required=True);q.add_argument('--split',choices=['val','test','ood'],default='test');q.add_argument('--resolution',type=int,default=64);q.add_argument('--chunk-size',type=int,default=4096);q.add_argument('--max-objects',type=int);q.add_argument('--device',default='cpu')
    a=sub.add_parser('aggregate');a.add_argument('--reports',nargs='+',required=True);a.add_argument('--output',required=True)
    args=p.parse_args()
    if args.command=='config':
        from star3d_run.config import make
        from star3d.io import write_json
        if Path(args.output).exists():raise FileExistsError(args.output)
        result=make(args.profile,args.variant,args.seed,args.world_size,args.micro_batch,args.precision);write_json(args.output,result)
    elif args.command=='train':
        from star3d_run.engine import launch
        result=launch(args.data,args.config,args.output,args.resume,args.stop_after)
    elif args.command=='export':
        from star3d_run.common import export_checkpoint
        result={'parameter_sha256':export_checkpoint(args.checkpoint,args.output)}
    elif args.command=='predict':
        import socket,sys
        def deny(*a,**k):raise PermissionError('Inference network connections disabled')
        socket.socket.connect=deny;socket.socket.connect_ex=deny;socket.create_connection=deny;socket.getaddrinfo=deny
        try:socket.create_connection(('127.0.0.1',9))
        except PermissionError:pass
        else:raise AssertionError('Network guard not active')
        from star3d_run.predict import run
        result=run(args.input,args.weights,args.output,args.resolution,args.chunk_size,args.max_chunks,args.device)
        assert 'star3d.geometry' not in sys.modules and 'star3d_run.workflow' not in sys.modules and 'star3d_run.metrics' not in sys.modules
        result.update(generator_or_grader_imported=False,python_socket_guard_checked=True)
    elif args.command=='grade':
        from star3d_run.workflow import grade_one
        result=grade_one(args.first,args.second,args.truth,args.object_id,args.kind,args.output)
    elif args.command=='evaluate':
        from star3d_run.workflow import evaluate
        result=evaluate(args.data,args.weights,args.output,args.split,args.resolution,args.chunk_size,args.max_objects,args.device)
    else:
        from star3d_run.report import aggregate
        from star3d.io import load_json,write_json
        if Path(args.output).exists():raise FileExistsError(args.output)
        result=aggregate([load_json(x) for x in args.reports]);write_json(args.output,result)
    print(json.dumps(result,ensure_ascii=False,allow_nan=False))

if __name__=='__main__':main()
