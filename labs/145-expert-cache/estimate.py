"""Transparent algebraic bounds, not measured hardware consumption."""
import argparse,math
from common import require,integer,new_dir,write_json
CONFIG={'layers':4,'width':64,'heads':4,'kv_heads':2,'ffn':128,'experts':4,'share':2,'context':256,'vocab':261}
def parameters(c):
 l,w,h,k,f,e,s,v=(c[n] for n in ['layers','width','heads','kv_heads','ffn','experts','share','vocab']);d=w//h;g=math.ceil(l/s)
 return v*w+l*(2*w+2*w*w+d+w*e+3*w*f*(e+1))+g*(2*w*k*d+d)+w
def estimates(batch=32,tokens=256):
 require(integer(batch,1,1024) and integer(tokens,1,4096),'Budget geometry');c=CONFIG;p=parameters(c);d=c['width']//c['heads'];groups=math.ceil(c['layers']/c['share'])
 return {'scope':'Formula estimates, not RSS/GPU/latency measurements','config':c,'parameters':p,'batch':batch,'tokens':tokens,'training_FP32_parameter_bytes':{'weights':4*p,'gradients':4*p,'Adam_moments':8*p,'sum':16*p,'extra_master_copy':0},'autocast_note':'Implemented BF16 training retains FP32 parameters/gradients/Adam state; activations can differ','shared_KV_FP32_bytes':2*batch*tokens*groups*c['kv_heads']*d*4,'duplicate_KV_FP32_bytes':2*batch*tokens*c['layers']*c['kv_heads']*d*4,'one_attention_scores_FP32_bytes':batch*c['heads']*tokens*tokens*4,'excluded':['all intermediate activations','autograd saved tensors','optimizer temporary buffers','allocator reservations','communication','Python interpreter'],'DDP_design_devices':[2,4,8],'DDP_executed':False,'expert_parallel_implemented':False}
def main():
 p=argparse.ArgumentParser();p.add_argument('--batch',type=int,default=32);p.add_argument('--tokens',type=int,default=256);p.add_argument('--out',required=True);a=p.parse_args();r=estimates(a.batch,a.tokens);out=new_dir(a.out);write_json(out/'estimates.json',r);print(r)
if __name__=='__main__':main()
