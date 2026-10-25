import argparse
import copy
from pathlib import Path
import shutil
import numpy as np
from star3d_assets.fieldio import read
from star3d.io import load_json,write_json,digest

def main(output):
    lab=Path(__file__).resolve().parent;source=lab/'results/pipeline-v1/in-place-field';out=Path(output)
    if out.exists():raise FileExistsError(out)
    out.mkdir(parents=True);arrays,identity=read(source);checks=[{'name':'valid_frozen_field','passed':True}]
    assert arrays['sdf'].shape==(16,16,16) and arrays['sdf'].max()<0
    mutations={
      'wrong_offset':lambda s:s.update(next_offset=4095),
      'missing_chunk':lambda s:s['chunks'].pop(),
      'duplicate_chunk':lambda s:s['chunks'].__setitem__(1,copy.deepcopy(s['chunks'][0])),
      'reordered_chunks':lambda s:s['chunks'].reverse(),
      'huge_chunk_size':lambda s:s['identity'].update(chunk_size=2**31),
      'negative_resolution':lambda s:s['identity'].update(resolution=-1)}
    for name,mutate in mutations.items():
        folder=out/name;shutil.copytree(source,folder);state=load_json(folder/'progress.json');mutate(state);write_json(folder/'progress.json',state)
        try:read(folder)
        except ValueError:checks.append({'name':name,'passed':True})
        else:raise AssertionError(name)
    for name in ['nonfinite','wrong_coordinates','wrong_dtype']:
        folder=out/name;shutil.copytree(source,folder);state=load_json(folder/'progress.json');chunk=folder/state['chunks'][0]['path']
        with np.load(chunk,allow_pickle=False) as f:data={k:f[k] for k in f.files}
        if name=='nonfinite':data['sdf'][0]=np.nan
        elif name=='wrong_coordinates':data['xyz'][0,0]+=.001
        else:data['material']=data['material'].astype('float64')
        np.savez_compressed(chunk,**data);state['chunks'][0]['sha256']=digest(chunk);write_json(folder/'progress.json',state)
        try:read(folder)
        except ValueError:checks.append({'name':name,'passed':True})
        else:raise AssertionError(name)
    write_json(out/'checks.json',{'passed':True,'checks':checks,'model_execution':0,'scope':'asset consumer validates field artifacts; original v1 inference producer remains frozen'})
    print(f'{len(checks)} field file checks passed')

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True);main(p.parse_args().output)
