import argparse
import json

def main():
    p=argparse.ArgumentParser(description='Lab154 original 3D field experiment')
    sub=p.add_subparsers(dest='command',required=True)
    data=sub.add_parser('generate');data.add_argument('--output',required=True);data.add_argument('--profile',choices=['diagnostic','cpu','gpu'],default='diagnostic')
    train=sub.add_parser('train');train.add_argument('--data',required=True);train.add_argument('--config',required=True);train.add_argument('--output',required=True);train.add_argument('--resume');train.add_argument('--stop-after',type=int)
    exp=sub.add_parser('export-weights');exp.add_argument('--checkpoint',required=True);exp.add_argument('--output',required=True)
    inf=sub.add_parser('infer-field');inf.add_argument('--input',required=True);inf.add_argument('--weights',required=True);inf.add_argument('--output',required=True);inf.add_argument('--resolution',type=int,default=64);inf.add_argument('--chunk-size',type=int,default=4096);inf.add_argument('--max-chunks',type=int)
    args=p.parse_args()
    if args.command=='generate':
        from star3d.data import build
        result=build(args.output,args.profile);print(json.dumps({'generated':len(result['objects']),'profile':args.profile}))
    elif args.command=='train':
        from star3d.train import run
        print(json.dumps(run(args.data,args.config,args.output,args.resume,args.stop_after),indent=2))
    elif args.command=='export-weights':
        from star3d.infer import export_weights
        print(json.dumps(export_weights(args.checkpoint,args.output)))
    elif args.command=='infer-field':
        from star3d.infer import run
        print(json.dumps(run(args.input,args.weights,args.output,args.resolution,args.chunk_size,args.max_chunks)))

if __name__=='__main__':main()
