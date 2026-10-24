from pathlib import Path
import argparse
import torch
from model import BoatFlow,DEFAULT_CONFIG
from protocol import write_json
def run(out):
    out=Path(out);out.mkdir(parents=True,exist_ok=False);torch.manual_seed(152);m=BoatFlow();p=sum(x.numel() for x in m.parameters());c=DEFAULT_CONFIG
    n=c['text_tokens']+c['frames']*(c['height']//c['patch'])*(c['width']//c['patch']);scores=c['heads']*n*n
    rows=[]
    for devices,micro,accum in [(1,2,4),(2,2,2),(4,2,1),(8,1,1)]:
        assert devices*micro*accum==8
        rows.append({'devices':devices,'micro_per_device':micro,'accumulation':accum,'global_batch':8,'ring_gradient_bytes_per_rank_per_sync_theory':2*(devices-1)/devices*p*4,'executed':False})
    r={'parameters':p,'parameter_tensors':len(list(m.parameters())),'sequence_positions':n,'video_positions':208,'FP32_weights_bytes':p*4,'FP32_weights_grad_Adam2_bytes':p*16,'single_sample_single_layer_score_elements':scores,'single_sample_single_layer_score_FP32_bytes':scores*4,'raw_RGB_video_FP32_bytes':13*3*32*32*4,'seven_channel_model_input_FP32_bytes':13*7*32*32*4,'future_loss_weight_sum_per_clip':12*3*(1024+31*19),'plans':rows,'scope':'Analytic tensor/parameter payloads only; no peak memory, speed or GPU cost measurement','neural_forward_calls':0,'optimizer_steps':0}
    assert p==74256 and n==217 and scores==188356;write_json(out/'report.json',r);print(r)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--out',required=True);run(p.parse_args().out)
