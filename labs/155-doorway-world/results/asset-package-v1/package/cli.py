import argparse
import json
def main():
    p=argparse.ArgumentParser(description='Lab155 paired-occlusion world experiment')
    sub=p.add_subparsers(dest='command',required=True)
    g=sub.add_parser('generate');g.add_argument('--profile',choices=['diagnostic','cpu-v1','gpu-scaled-v1'],required=True);g.add_argument('--out',required=True)
    v=sub.add_parser('verify-data');v.add_argument('--data',required=True)
    t=sub.add_parser('train');t.add_argument('--profile',choices=['diagnostic','cpu-v1','gpu-scaled-v1'],required=True);t.add_argument('--model',choices=['M','S','V'],required=True)
    t.add_argument('--seed',type=int,default=17);t.add_argument('--data',required=True);t.add_argument('--out',required=True);t.add_argument('--resume');t.add_argument('--stop-after',type=int);t.add_argument('--device',default='cpu')
    i=sub.add_parser('infer');i.add_argument('--weights',required=True);i.add_argument('--observations',required=True);i.add_argument('--out',required=True);i.add_argument('--targets');i.add_argument('--branch-mode',choices=['argmax','sample'],default='argmax');i.add_argument('--draw-index',type=int,default=0);i.add_argument('--chunk-size',type=int,default=1024)
    a=p.parse_args()
    if a.command=='generate':
        from doorway_world.data import generate
        r=generate(a.profile,a.out)
    elif a.command=='verify-data':
        from doorway_world.data import verify
        r=verify(a.data);r={k:v for k,v in r.items() if k!='files'}
    elif a.command=='train':
        from doorway_world.learning import train,config
        r=train(a.data,a.out,config(a.profile,a.model,a.seed),a.resume,a.stop_after,a.device)
    else:
        import socket
        def deny(*a,**k):raise PermissionError('Inference network calls disabled at Python level')
        socket.socket.connect=deny;socket.socket.connect_ex=deny;socket.create_connection=deny;socket.getaddrinfo=deny
        from doorway_world.infer import predict
        r=predict(a.weights,a.observations,a.out,a.branch_mode,a.draw_index,a.targets,a.chunk_size)
    print(json.dumps(r,ensure_ascii=False))
if __name__=='__main__':main()
