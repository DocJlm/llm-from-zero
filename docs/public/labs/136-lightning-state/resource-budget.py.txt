"""Arithmetic for a proposed experiment. No timing, training, hardware discovery or price lookup."""
from pathlib import Path
import argparse,hashlib,json

def calculate(c):
    h,d,n,l,f=c['heads'],c['head_dim'],c['hidden_size'],c['layers'],c['intermediate_size']
    assert h*d==n and l==2 and c['optimizer_steps_per_run']%3==0
    vocab=c['keys']+c['values']+len(c['special_tokens'])
    components={'input_embedding':vocab*n,'output_head_untied':vocab*n,'final_RMSNorm':n,
      'attention_QKV_per_layer':3*n*n,'attention_output_per_layer':n*n,'common_output_gate_per_layer':n*n,
      'common_attention_RMSNorm_per_layer':n,'gated_MLP_per_layer':3*n*f,'two_external_RMSNorms_per_layer':2*n}
    per_layer=sum(v for k,v in components.items() if k.endswith('per_layer'))
    parameters=vocab*n*2+n+l*per_layer
    variants=len(c['history_events'])*c['layouts_per_length']*c['queries_per_layout']
    seq=[3*m+6 for m in c['history_events']]
    presentations=c['optimizer_steps_per_run']*c['global_batch'];tokens=c['optimizer_steps_per_run']//3*c['global_batch']*sum(seq)
    runs=len(c['architectures'])*len(c['initialization_seeds']);batch=c['global_batch'];longest=max(seq)
    linear_one=batch*h*d*d*4;softmax_one=2*batch*h*longest*d*4
    return {'status':'calculated_design_not_measured_training_or_peak_memory','vocabulary':vocab,'parameter_components':components,'parameters_each_architecture':parameters,
      'sequence_lengths_including_BOS_answer_EOS':seq,'variants_per_world':variants,'unique_variants_by_split':{k:v*variants for k,v in c['worlds'].items()},
      'planned_runs':runs,'presentations_per_run':presentations,'input_token_positions_per_run':tokens,'supervised_targets_per_run':presentations*c['supervised_targets_per_sequence'],
      'input_token_positions_all_runs':runs*tokens,'supervised_targets_all_runs':runs*presentations*c['supervised_targets_per_sequence'],
      'toy_FP32_parameter_gradient_Adam_bytes':parameters*16,'toy_one_attention_score_tensor_bytes':batch*h*longest**2*4,
      'toy_decode_cache_FP32_bytes_at_longest_batch8':{'linear_linear':2*linear_one,'softmax_softmax':2*softmax_one,'linear_softmax':linear_one+softmax_one},
      'published_configuration_estimates':{'linear_state_FP32_single_sequence_bytes':70*64*128*128*4,'KV_BF16_at_1048576_tokens_single_sequence_bytes':2*10*8*128*2**20*2,'reported_456B_BF16_weight_payload_bytes':456_000_000_000*2},
      'excluded':'allocator overhead, temporary tensors, retained autograd activations, gradients of activations, collectives, framework buffers, model quality, throughput, time and prices; input-token positions are not FLOPs'}

if __name__=='__main__':
    if not __debug__:raise SystemExit('Do not use -O; design assertions are required.')
    ap=argparse.ArgumentParser();ap.add_argument('--out',required=True);args=ap.parse_args();out=Path(args.out)
    if out.exists():raise SystemExit('output already exists; no overwrite')
    cfg=Path(__file__).with_name('training-config.json');report=calculate(json.loads(cfg.read_bytes()))
    report['config_sha256']=hashlib.sha256(cfg.read_bytes()).hexdigest();report['script_sha256']=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    out.mkdir(parents=True);(out/'resource-estimates.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps({k:report[k] for k in ['parameters_each_architecture','planned_runs','input_token_positions_all_runs']}))
