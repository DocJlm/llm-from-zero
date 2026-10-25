import argparse
from pathlib import Path
import numpy as np
from star3d.io import write_json,load_json,digest

def main():
    p=argparse.ArgumentParser(description='Lab154 exported asset and file-based scoring')
    s=p.add_subparsers(dest='command',required=True)
    f=s.add_parser('export-field');f.add_argument('--field',required=True);f.add_argument('--output',required=True)
    c=s.add_parser('control');c.add_argument('--variant',choices=['oracle','copy_back','thin_slab','gray','baked_lighting'],required=True);c.add_argument('--light',type=int,choices=[0,1],default=0);c.add_argument('--output',required=True)
    e=s.add_parser('score');e.add_argument('--asset',required=True);e.add_argument('--truth',required=True);e.add_argument('--paired-asset');e.add_argument('--output',required=True)
    args=p.parse_args()
    if args.command=='control':
        from star3d_assets.controls import build
        print(build(args.output,args.variant,args.light))
    elif args.command=='export-field':
        from star3d_assets.fieldio import read
        from star3d_assets.mesh import extract,sample_grid,grid_normals
        from star3d_assets.gltf import export
        arrays,identity=read(args.field);values=arrays['sdf'];out=Path(args.output)
        if out.exists():raise FileExistsError(out)
        if not values.min()<0<values.max():
            out.mkdir(parents=True);write_json(out/'failure.json',{'status':'no_zero_crossing','field_identity':identity,'min':float(values.min()),'max':float(values.max()),'mesh_exported':False})
            print('No zero crossing; failure recorded, no asset created');return
        vertices,faces=extract(values)
        def material(p):
            m=sample_grid(arrays['material'],p);z=sample_grid(arrays['star'],p);prob=1/(1+np.exp(-np.clip(z,-80,80)))
            return np.concatenate([m,prob[:,None]],-1)
        export(out,vertices,faces,material,lambda p:grid_normals(values,p),{'kind':'learned_field','field_identity':identity})
        print(out/'asset.gltf')
    else:
        from star3d_assets.assess import score
        out=Path(args.output)
        if out.exists():raise FileExistsError(out)
        result,_=score(args.asset,load_json(args.truth),args.paired_asset);write_json(out,result);print(result['gates'])

if __name__=='__main__':main()
