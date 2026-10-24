"""Shape/accounting estimates, never measured peak memory or hardware speed."""
import argparse
from common import new_dir,write_json
from model import Model,Draft,Config
p=argparse.ArgumentParser();p.add_argument('--out',required=True);a=p.parse_args();out=new_dir(a.out)
target=Model();target.requires_grad_(False);draft=Draft(target)
n=sum(p.numel() for p in target.parameters());nd=sum(p.numel() for p in draft.parameters());assert n==200768 and nd==82432
rows=[]
for batch in [1,16,32]:
    for tokens in [261,512,1024]:
        rows.append({'batch':batch,'tokens':tokens,'FP32_target_KV_bytes':batch*tokens*4*2*2*16*4,'FP32_one_decoder_attention_scores_bytes':batch*4*tokens*tokens*4,'FP32_one_vision_attention_scores_bytes':batch*4*480*480*4})
result={'parameters':{'target':n,'draft_additional':nd,'target_and_draft':n+nd},'FP32_target_weight_bytes':4*n,'FP32_target_weight_gradient_Adam_m_v_bytes':16*n,'FP32_draft_weight_gradient_Adam_m_v_bytes':16*nd,'conditional_shapes':rows,'excludes':['activations and backward saved tensors','softmax or temporary copies beyond one stated tensor','allocator fragmentation','draft context/KV','communication workspaces','frozen target activations during draft training'],'measured_peak_or_speed':False,'neural_forward_calls':0}
write_json(out/'result.json',result);print({'parameters':result['parameters'],'shape_rows':len(rows),'measured_peak':False})
