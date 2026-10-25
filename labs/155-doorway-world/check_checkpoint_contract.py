import argparse,copy,json
from pathlib import Path
from doorway_world.learning import load_torch,save_torch,train,config
from doorway_world.io import write_json
def main(data,checkpoint,out):
    out=Path(out);out.mkdir(parents=True,exist_ok=False);state=load_torch(checkpoint);cfg=config('diagnostic','M',17)
    cases={
        'wrong_data':lambda s:s.update(manifest_sha256='0'*64),
        'wrong_source':lambda s:s.update(source='0'*64),
        'wrong_device':lambda s:s.update(device='cuda:0'),
        'wrong_model':lambda s:s['config'].update(model='S'),
        'wrong_seed':lambda s:s['config'].update(seed=29),
        'scheduler_cursor':lambda s:s['scheduler'].update(updates=0)}
    rows=[]
    for name,mut in cases.items():
        s=copy.deepcopy(state);mut(s);p=out/'local-checkpoints'/f'{name}.pt';save_torch(p,s)
        destination=out/f'rejected-{name}'
        try:train(data,destination,cfg,resume=p)
        except ValueError as e:
            assert not destination.exists();rows.append({'case':name,'error':str(e),'output_created':False})
        else:raise AssertionError(name)
    for step in [0,5,13]:
        destination=out/f'rejected-stop-{step}'
        try:train(data,destination,cfg,resume=checkpoint,stop_after=step)
        except ValueError as e:
            assert not destination.exists();rows.append({'case':f'stop-{step}','error':str(e),'output_created':False})
        else:raise AssertionError(step)
    p=out/'local-checkpoints/bad-bytes.pt';save_torch(p,state)
    raw=p.read_bytes();p.write_bytes(raw[:-1]+bytes([raw[-1]^1]))
    try:load_torch(p)
    except ValueError as e:rows.append({'case':'checksum','error':str(e),'output_created':False})
    else:raise AssertionError('Checksum')
    result={'passed':True,'rejections':rows,'groups':len(rows),'neural_forwards':0,'optimizer_updates':0}
    write_json(out/'checks.json',result);print(json.dumps(result))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--data',required=True);p.add_argument('--checkpoint',required=True);p.add_argument('--out',required=True);a=p.parse_args();main(a.data,a.checkpoint,a.out)
