"""Static matrix/storage accounting, not hardware memory or speed measurements."""
import argparse
from common import new_dir,write_json,require
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--out',required=True);args=ap.parse_args();out=new_dir(args.out)
 h,q,kv,d,layers,E,k,width,dense,V=64,4,2,24,4,8,2,32,192,266
 attention=h*(2*q*d+2*kv*d)+2*d;dense_ff=3*h*dense;moe_ff=(E+1)*3*h*width+h*E;block_norm=2*h
 main=2*V*h+layers*(attention+block_norm)+dense_ff+(layers-1)*moe_ff+h
 mtp=2*h+2*h*h+attention+block_norm+moe_ff+h;total=main+mtp;require((main,mtp,total)==(312832,82800,395632),'Parameter arithmetic')
 cases=[]
 for B in [1,2,8]:
  for T in [128,263,1024]:
   for size in [2,4,8]:
    mainkv=2*B*kv*d*layers*T*size;mtpkv=2*B*kv*d*max(0,T-1)*size
    cases.append({'batch':B,'main_slots':T,'mtp_slots':T-1,'element_bytes':size,'main_KV_bytes':mainkv,'mtp_KV_bytes':mtpkv,'sum_KV_bytes':mainkv+mtpkv})
 report={'passed':True,'parameters':{'main':main,'mtp_added':mtp,'total':total,'frozen_bias_elements':4*E},'FP32_training_base_bytes':{'weights':4*total,'gradients':4*total,'adam_moments':8*total,'sum':16*total},'KV_cases':cases,'DDP_design':[{'cards':n,'global_questions':32,'questions_per_rank':32//n,'mode_samples_per_rank':96//n,'replicated_parameters_per_rank':total} for n in [1,2,4,8]],'omits':['activations','temporary attention scores','branch copies','allocator overhead','communication workspace','checkpoint serialization','any separate master-weight copy'],'measured_memory':None,'measured_speed':None,'GPU_executed':False};write_json(out/'estimates.json',report);print({'parameters':report['parameters'],'KV_cases':len(cases),'static_only':True})
if __name__=='__main__':main()
