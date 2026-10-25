import argparse,json,sys
def main():
    p=argparse.ArgumentParser(description='Lab155 persistent assets and independent file scoring')
    sub=p.add_subparsers(dest='command',required=True)
    e=sub.add_parser('export');e.add_argument('--prediction',required=True);e.add_argument('--out',required=True)
    r=sub.add_parser('render');r.add_argument('--asset',required=True);r.add_argument('--targets',required=True);r.add_argument('--out',required=True)
    s=sub.add_parser('score');s.add_argument('--asset',required=True);s.add_argument('--renders',required=True);s.add_argument('--data',required=True);s.add_argument('--world',required=True);s.add_argument('--out',required=True);s.add_argument('--mode',choices=['single','dual'],default='dual')
    v=sub.add_parser('score-pixels');v.add_argument('--predictions',required=True);v.add_argument('--data',required=True);v.add_argument('--world',required=True);v.add_argument('--out',required=True);v.add_argument('--mode',choices=['single','dual'],default='dual')
    a=p.parse_args()
    if a.command=='export':
        from doorway_assets.decode import export
        result=export(a.prediction,a.out)
    elif a.command=='render':
        import socket
        def deny(*a,**k):raise PermissionError('Python socket guard')
        socket.socket.connect=deny;socket.socket.connect_ex=deny;socket.create_connection=deny;socket.getaddrinfo=deny
        from doorway_assets.render import run
        result=run(a.asset,a.targets,a.out)
        assert all(name not in sys.modules for name in ['doorway_assets.decode','doorway_assets.score','doorway_world.geometry','doorway_world.data','doorway_world.learning','torch'])
    elif a.command=='score':
        from doorway_assets.score import grade
        result=grade(a.asset,a.renders,a.data,a.world,a.out,a.mode)
    else:
        from doorway_assets.score import grade_pixels
        result=grade_pixels(a.predictions,a.data,a.world,a.out,a.mode)
    print(json.dumps(result,ensure_ascii=False,allow_nan=False))
if __name__=='__main__':main()
