import argparse
from common import fresh,save
from reference import frame_grid
p=argparse.ArgumentParser();p.add_argument('--output',required=True);a=p.parse_args();rows=[]
for requested in [120,240,345]:
 f=frame_grid(requested)
 for condition_images in [0,1,2]:
  video=f['video_latents']*24*42;audio=2*f['audio_latents_per_channel'];condition=condition_images*24*42;text=100;n=text+condition+audio+video
  rows.append({'requested_frames':requested,'aligned_frames':f['aligned'],'seconds':f['aligned']/24,'condition_images_assumed_target_size':condition_images,'text_rows_assumed':text,'video_rows':video,'audio_rows':audio,'total_rows':n,'one_bf16_hidden_state_bytes':n*5376*2,'hypothetical_bf16_scores_one_head_bytes':n*n*2,'dense_33B_bf16_weights_bytes':33_000_000_000*2,'excludes':'Encoder/VAE weights,other activations,optimizer,communication,allocator/offload;no measured memory or cost'})
out=fresh(a.output);save(out/'estimates.json',{'kind':'formula_estimates_only','rows':rows,'grid_points20_typical_model_calls':19,'audio_and_video_schedulers_do_not_double_forward_count':True});print('9formula budgets saved')
