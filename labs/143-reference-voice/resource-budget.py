import argparse
from pathlib import Path
from common import fresh,save,load
p=argparse.ArgumentParser();p.add_argument('--output',required=True);a=p.parse_args();parameters=load(Path(__file__).with_name('model-check-v1')/'results.json')['parameters'];rows=[]
for name,v in parameters.items():rows.append({'model':name,**v,'FP32_parameter_gradient_Adam_moment_bytes':4*v['total']+12*v['trainable'],'excludes':['activations','attention buffers','allocator overhead','temporary tensors','checkpoint copies']})
out=fresh(a.output);save(out/'estimates.json',{'source':'Actual parameter counts frommodel-check-v1;memory is formula only,not apeak measurement','rows':rows,'sequence_lengths':{'joint_or_frozen_full':74,'prompt_full':133},'materialized_attention_score_example':{'batch':16,'heads':4,'layers':2,'length':133,'bytes_per_value':4,'bytes':16*4*2*133*133*4,'scope':'One score tensor perlayer only;not total activation memory'},'full_training_updates_per_seed':{'Encoder':500,'AR':2000,'Latent':1000,'Flow':1000,'PVC':100},'GPU_timing_measured':False,'cloud_fees':0});print({'models':len(rows)})
