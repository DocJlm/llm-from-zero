from pathlib import Path
import argparse,json
from model import Editor,Config
from spec import canonical
def main(out):
    out.mkdir(parents=True,exist_ok=False);c=Config();model=Editor(c);p=sum(v.numel() for v in model.parameters())
    result={'parameter_count':p,'same_parameterization_for_arms':['text','clean','noisy'],'FP32_bytes':{'weights':4*p,'gradients':4*p,'Adam_moments':8*p,'weight_grad_moment_subtotal':16*p,'prefix_KV_one_request':c.layers*2*c.heads*c.prefix_length*(c.width//c.heads)*4,'one_layer_eager_attention_scores_B1':c.heads*(c.prefix_length+1+c.image_tokens)**2*4},'not_peak_memory':True,'excluded':['activations','backward_saved_values','temporary_buffers','serialization','allocator_reserve','distributed_communication'],'planned_DDP':[{'gpus':1,'micro_per_rank':4,'accumulation':4,'global_batch':16},{'gpus':2,'micro_per_rank':4,'accumulation':2,'global_batch':16},{'gpus':4,'micro_per_rank':4,'accumulation':1,'global_batch':16},{'gpus':8,'micro_per_rank':2,'accumulation':1,'global_batch':16}],'measurement_status':'CPU shape/parameter arithmetic only; no GPU, throughput, peak-memory or cost measurements','neural_forwards':0,'optimizer_steps':0}
    assert all(r['gpus']*r['micro_per_rank']*r['accumulation']==r['global_batch'] for r in result['planned_DDP'])
    (out/'result.json').write_bytes(canonical(result)+b'\n');print(json.dumps(result,ensure_ascii=False))
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--out',type=Path,required=True);a=ap.parse_args();main(a.out)
