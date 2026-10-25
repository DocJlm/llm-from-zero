"""Portable reader entry: exposes only operations included in the bundle."""
import argparse,json,socket,sys
def main():
    p=argparse.ArgumentParser(description='Lab155 portable inference, asset export and triangle replay')
    sub=p.add_subparsers(dest='command',required=True)
    i=sub.add_parser('infer');i.add_argument('--weights',required=True);i.add_argument('--observations',required=True);i.add_argument('--out',required=True)
    i.add_argument('--targets');i.add_argument('--branch-mode',choices=['argmax','sample'],default='argmax');i.add_argument('--draw-index',type=int,default=0);i.add_argument('--chunk-size',type=int,default=1024)
    e=sub.add_parser('export');e.add_argument('--prediction',required=True);e.add_argument('--out',required=True)
    r=sub.add_parser('render');r.add_argument('--asset',required=True);r.add_argument('--targets',required=True);r.add_argument('--out',required=True)
    a=p.parse_args()
    def deny(*a,**k):raise PermissionError('Python socket guard')
    socket.socket.connect=deny;socket.socket.connect_ex=deny;socket.create_connection=deny;socket.getaddrinfo=deny
    if a.command=='infer':
        from doorway_world.infer import predict
        result=predict(a.weights,a.observations,a.out,a.branch_mode,a.draw_index,a.targets,a.chunk_size)
    elif a.command=='export':
        from doorway_assets.decode import export
        result=export(a.prediction,a.out)
    else:
        from doorway_assets.render import run
        result=run(a.asset,a.targets,a.out)
        assert 'torch' not in sys.modules and 'doorway_assets.decode' not in sys.modules
    assert all(n not in sys.modules for n in ['doorway_assets.score','doorway_world.geometry','doorway_world.data','doorway_world.learning'])
    print(json.dumps(result,ensure_ascii=False,allow_nan=False))
if __name__=='__main__':main()
