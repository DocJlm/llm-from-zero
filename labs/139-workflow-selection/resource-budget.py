import argparse
from pathlib import Path
from common import fresh,save

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True);args=ap.parse_args();out=fresh(args.output)
    p=2*512*128+2*(4*128*128+2*128*512+2*128)+128
    assert p==524928
    rows=[]
    for devices,micro in [(1,8),(2,4),(4,2),(8,1)]:
        assert devices*micro*4==32
        rows.append({'devices':devices,'microbatch_per_device':micro,'accumulation':4,'global_batch':32,'parameter_gradient_Adam_FP32_bytes_per_replica_lower_bound':16*p,'KV_FP32_bytes_if_caching_256_positions':2*2*256*128*4*micro,'measured':False})
    save(out/'results.json',{'passed':True,'parameters':p,'rows':rows,'excludes':['activation','attention intermediates','allocator','mixedprecisionmastercopies','communication','data'],'not_memory_capacity_estimate':True,'planned_SFT_updates_per_seed':100,'planned_model_seeds':[139,239,339],'planned_full_SFT_runs_executed':0,'GPU_runs_executed':0,'cloud_cost':None})
    print({'passed':True,'parameters':p,'FP32_Adam_lower_bound_bytes':16*p,'GPU_runs':0})
if __name__=='__main__':main()
