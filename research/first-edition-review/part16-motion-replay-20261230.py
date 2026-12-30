"""Rebuild the six chosen checkpoints' public first test group, one clip at a time."""
from pathlib import Path
import json,sys,platform
from tempfile import TemporaryDirectory
from part11_proof import git,digest,sha,ROOT,HERE,read
from part16_public import public_files
import torch
import numpy as np

SELF=Path(__file__).resolve()
if not __debug__:raise ValueError('Enable assertions')
pin='e8175985c67ca3e3d21d4577dc2f1d34c0fe4342'
lab='labs/112-video-generation/'
base='research/first-edition-review/part16-lab112/'
public='docs/public/labs/video-motion/'
torch.set_num_threads(1)
torch.set_num_interop_threads(1)
torch.use_deterministic_algorithms(True)
torch.backends.fp32_precision="ieee"
torch.backends.mkldnn.matmul.fp32_precision="ieee"
torch.backends.mkldnn.conv.fp32_precision="ieee"
inputs={}
outputs={}
with TemporaryDirectory(dir=ROOT/'tmp',prefix='motion152-') as dirname:
    work=Path(dirname).resolve()
    def put(k):
        p=work/k
        assert not p.exists() and p.resolve().is_relative_to(work)
        p.parent.mkdir(parents=True,exist_ok=True)
        raw=git(pin,k)
        if (ROOT/k).is_file():assert digest(ROOT/k)==sha(raw)
        p.write_bytes(raw)
        inputs[k]=sha(raw)
        return p
    for k in ['b_build_data_v2.py','b_flow_experiment_v1.py','b_read_motion.py','b_read_splits.py',
              'b-experiment-v1.json','b-data-inputs-v2.json','results/b-data-family-v2/clips.jsonl']:
        put(lab+k)
    sys.path.insert(0,str(work/lab))
    import b_flow_experiment_v1 as flow
    import b_read_motion as reader
    cfg,data,rows=flow.setup()
    assert cfg['sample_steps']==32
    lock=put(base+'selection-v1/selection.json')
    assert digest(lock)==read(put(base+'selection-v1/COMMITTED.json'))['selection']
    selected=read(lock)['choices']
    assert len(selected)==6
    keys={public+'index.json'}
    records=reader.inputs()
    assert len(records)==6
    for row in records:
        keys.add(public+row+'.rgb')
        for run in selected:
            for seed in (101,103,107,109):keys.add(public+run+'-'+str(seed)+'-'+row+'.rgb')
    for k,b in public_files(pin,sorted(keys)):
        p=work/k
        assert p.resolve().is_relative_to(work) and not p.exists()
        p.parent.mkdir(parents=True,exist_ok=True)
        p.write_bytes(b)
        inputs[k]=sha(b)
    index=read(reader.PUBLIC/'index.json')
    checks=reader.check()
    print('inputs',len(inputs),'checked',len(checks),flush=True)
    for run,winner in selected.items():
        arch,training=run.split('-')
        training=int(training)
        step=winner['step']
        assert step==index['choices'][run]==200
        key=base+f'training-v1/{run}/step-{step:06}.pt'
        cp=put(key)
        put(key+'.sha256')
        assert digest(cp)==winner['checkpoint']
        state=flow.read_state(cp,cfg)
        assert (state['architecture'],state['seed'],state['step'],state['torch_version'],state['device'])==(arch,training,step,str(torch.__version__),'cpu')
        model=flow.make_model(cfg,arch,training)
        model.load_state_dict(state['model'],strict=True)
        for seed in (101,103,107,109):
            for name,row in records.items():
                pixels,extra=flow.generate(model,row,data,seed,cfg['sample_steps'])
                clip=f'{run}-{seed}-{name}'
                raw=(reader.PUBLIC/(clip+'.rgb')).read_bytes()
                assert pixels.shape==(9,64,64,3) and pixels.dtype==np.uint8
                assert pixels.tobytes()==raw and sha(raw)==index['clips'][clip]['sha256'],clip
                outputs[clip]=dict(sha256=sha(raw),valid=checks[clip]['valid'],success=checks[clip]['success'],**extra)
            print(run,seed,len(outputs),flush=True)
    assert set(outputs)==set(index['clips'])
    assert all(digest(work/k)==v for k,v in inputs.items())
assert not work.exists()
totals={}
for arch in ['independent','coupled']:
    batch=[v for k,v in outputs.items() if k.startswith(arch+'-')]
    assert len(batch)==72
    totals[arch]=dict(valid_frames=sum(v['valid'] for v in batch),successful_clips=sum(v['success'] for v in batch))
report=dict(pin=pin,driver=digest(SELF),helper=digest(HERE/'part11_proof.py'),public_reader=digest(HERE/'part16_public.py'),
            python=platform.python_version(),torch=str(torch.__version__),numpy=np.__version__,inputs=inputs,
            outputs=outputs,totals=totals,clips=len(outputs),future_frames=len(outputs)*8,bytes_compared=9*64*64*3*len(outputs),
            model_calls=32*len(outputs),training_updates=0,released=True)
if '--record' in sys.argv:
    with SELF.with_suffix('.json').open('x',encoding='utf8',newline='\n') as f:
        json.dump(report,f,indent=2,ensure_ascii=False,allow_nan=False)
        f.write('\n')
print('released',totals)
