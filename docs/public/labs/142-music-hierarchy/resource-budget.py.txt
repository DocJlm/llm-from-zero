import argparse
from common import fresh,save
from reference import window_plan
p=argparse.ArgumentParser();p.add_argument('--output',required=True);a=p.parse_args();d=64;ff=128
block=4*d*d+4*d+(2*d*ff+ff+d)+4*d
ar=40*d+72*d+d+512*d+8*d+3*block+4*d+65*72
flow=9+(64*32+32)+(40*64+64)+(2*64+64+64*64+64)+(64+64)+2*block+128+(64*8+8)
assert ar==145864 and flow==76785
rows=[]
for frames in [25,200,7500,9000]:
    w=window_plan(frames);rows.append({'frames':frames,'nominal_seconds':frames/25,'Music3_continuous_BF16_bytes':frames*8*4096*2,'codebook_information_bits':frames*84,'uint16_code_storage_bytes':frames*16,'Music3_chunks':len(w['chunks']),'Music3_default_DiT_forwards':w['default30step_CFG2_forward_calls'],'native_sample_count_formula':w['samples_per_channel']})
out=fresh(a.output);save(out/'estimates.json',{'kind':'Formula-only,not measured memory/speed/cost','tiny_parameters':{'AR':ar,'Flow_hidden':flow,'Flow_mean':flow-8},'FP32_parameter_gradient_Adam_bytes':{'AR':ar*16,'Flow_hidden':flow*16},'one_global_state_B8_T400_D64_F32_bytes':8*400*64*4,'one_local_state_B8_T400_depth8_D64_F32_bytes':8*400*8*64*4,'Music3_KV_BF16_bytes_per_position_two_CFG_rows':294912,'examples':rows,'scope':'Teacher-forced tiny implementation batches depth positions;inference recomputes prefixes without KVcache;not production throughput'});print({'AR':ar,'Flow':flow})
