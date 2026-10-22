"""Integer planning values; no measured RAM, wall time, GPU usage or prices."""
from pathlib import Path
import argparse,json,sys
from fractions import Fraction

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--out',type=Path,required=True);a=ap.parse_args()
    if a.out.exists():raise SystemExit('output exists; no overwrite')
    parameters=2*20*128+2*(4*128*128+2*128*512+2*128)+128
    assert parameters==398976
    layouts=[]
    for devices,worlds_per_microbatch,accumulations in [(1,1,8),(1,2,4),(2,2,2),(4,1,2),(8,1,1)]:
        assert devices*worlds_per_microbatch*accumulations==8
        # DDP mean over ranks of local sums multiplied by world_size/8.
        per_world=Fraction(devices,8)/devices;assert per_world==Fraction(1,8)
        layouts.append({'devices':devices,'worlds_per_rank_microbatch':worlds_per_microbatch,'accumulations':accumulations,'local_world_loss_sum_multiplier':str(Fraction(devices,8)),'effective_global_world_coefficient':str(per_world),'actual_distributed_execution':False})
    result={'kind':'design_estimates_not_measurements','parameters':parameters,'FP32_parameter_gradient_Adam_payload_bytes':16*parameters,'FP64_parameter_gradient_Adam_payload_bytes':32*parameters,'global_worlds':8,'requests_per_world':4,'max_positions_per_request':64,'unshared_input_position_upper_bound':2048,'one_layer_one_FP32_attention_matrix_bytes':32*4*64*64*4,'not_peak_memory':True,'dense_tree_mask_can_cost_more_than_saved_prefix_work':True,'DDP_gradient_mean_layouts':layouts,'whole_world_stays_on_one_rank':True,'cloud_fees':0,'observed_GPU_results':False,'orig_argv':sys.orig_argv}
    a.out.mkdir(parents=True);(a.out/'resource-estimates.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print(json.dumps({'parameters':parameters,'FP32_state_bytes':16*parameters,'layouts':len(layouts)}))
if __name__=='__main__':main()
