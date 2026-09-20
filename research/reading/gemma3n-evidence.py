"""Original CPU arithmetic probes. No model weights, network, or Gemma inference.

Text shapes: fixed Transformers c587bc8; historical constructors include K/V in
shared layers, current constructors omit them. E2 layer/width values additionally
come from the official slicing CSV. See gemma3n-primary.md for the evidence limits.
"""
from pathlib import Path
import argparse
import ast
import csv
import hashlib
import json
import math
import platform

ROOT = Path(__file__).resolve().parents[2]
REF = ROOT / '.references/google-primary/gemma3n'


def integer_expression(node):
    """Only integer literals, multiplication and lists; never eval source data."""
    if isinstance(node, ast.List):
        return [integer_expression(x) for x in node.elts]
    if isinstance(node, ast.Constant) and type(node.value) is int:
        return node.value
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Mult):
        return integer_expression(node.left) * integer_expression(node.right)
    raise ValueError('Unsupported expression in fixed slicing CSV')


def count_text(widths, *, omit_shared_kv):
    layers = len(widths)
    d, h, kv, p, a, rank = 2048, 256, 2, 256, 4, 64
    kv_layers = 20 if omit_shared_kv else layers
    terms = {
        'main_embedding': 262400*d,
        'per_layer_embedding_only': 262144*layers*p,
        'q_and_o': layers*2*d*d,
        'k_and_v': kv_layers*2*d*kv*h,
        'q_and_k_norm': (layers+kv_layers)*h,
        'gated_ffn': sum(3*d*i for i in widths),
        'four_block_norms': layers*4*d,
        'altup_per_block': layers*(d+a*a+a**3+d*a+d),
        'laurel': layers*(2*d*rank+d),
        'per_layer_gate_projection_norm': layers*(2*d*p+d),
        'global_per_layer_projection': d*layers*p,
        'global_per_layer_projection_norm': p,
        'altup_input_output_projections': 2*(a-1)*d*d,
        'final_norm': d,
    }
    embeddings = terms['main_embedding']+terms['per_layer_embedding_only']
    total = sum(terms.values())
    return dict(terms=terms, text_total=total, embeddings=embeddings,
                core_excluding_both_embedding_tables=total-embeddings,
                has_separate_untied_lm_head=False,
                excludes='vision, audio, multimodal adapters, runtime buffers')


def matvec(matrix, vector):
    return [math.fsum(w*x for w, x in zip(row, vector)) for row in matrix]


def tiny_ffn():
    x = [1.0, 2.0]
    gate = [[1., 0.], [0., 1.], [1., 1.], [-1., 1.]]
    up = [[1., 1.], [2., 0.], [0., 2.], [1., -1.]]
    down = [[1., 2., 3., 4.], [2., -1., 0., 1.]]
    # Tanh GELU matches the fixed text configuration, with illustrative weights.
    def gelu(v):
        return .5*v*(1+math.tanh(math.sqrt(2/math.pi)*(v+.044715*v**3)))
    hidden = [gelu(g)*u for g, u in zip(matvec(gate,x),matvec(up,x))]
    sliced = matvec([r[:2] for r in down], hidden[:2])
    zeroed = matvec(down, hidden[:2]+[0.,0.])
    assert sliced == zeroed
    return dict(input=x, full_hidden=hidden, full_output=matvec(down,hidden),
                prefix_output=sliced, zeroed_suffix_output=zeroed,
                caveat='Slicing equality is algebra, not evidence that an arbitrarily trained model retains quality.')


def tiny_ple():
    vocab,layers,dim = 5,3,2
    table = [[[100*t+10*l+c for c in range(dim)] for l in range(layers)] for t in range(vocab)]
    ids=[2,2,4]
    lookup=[table[t] for t in ids]
    onehot=[[[sum((t==idx)*table[t][l][c] for t in range(vocab))
               for c in range(dim)] for l in range(layers)] for idx in ids]
    assert lookup == onehot
    cached={t:table[t] for t in set(ids)}
    assert [cached[t] for t in ids] == lookup
    return dict(ids=ids, lookup=lookup, onehot_equal=True, unique_rows=len(cached),
                table_elements=vocab*layers*dim, gathered_elements=len(ids)*layers*dim,
                cached_unique_elements=len(cached)*layers*dim,
                caveat='Only token-ID table lookup is cached here; contextual projection/gating and transfer cost remain.')


def cache_account(layers):
    length, window, kv, head, batch, bytes_per = 32768,512,2,256,1,2
    unit=2*batch*kv*head*bytes_per
    source=[i if i<20 else (19 if (i+1)%5==0 else 18) for i in range(layers)]
    assert len(set(source))==20 and source[20:25]==[18,18,18,18,19]
    return dict(batch=batch, context=length, window=window, kv_heads=kv, head_dim=head,
                bytes_per_element=bytes_per, source_layers=source,
                unique_cache_sources=20,
                ideal_full_window_bytes=(16*window+4*length)*unit,
                dynamic_retained_tensor_numel_bytes=(16*(window-1)+4*length)*unit,
                independent_layers_ideal_bytes=((layers-layers//5)*window+(layers//5)*length)*unit,
                jax_init_all_layers_same_length_bytes=layers*length*unit,
                caveat='Logical tensor bytes only, not allocator/storage peak; ignores positions, masks, activations and temporary concat buffers.')


def template_probe():
    # Public model API includes the literal template, despite resolve-file gating.
    import jinja2
    def fail(message):
        raise ValueError(message)
    metadata=json.loads((REF/'hf/gemma-3n-E2B-it/api-model.json').read_text(encoding='utf8'))
    template=metadata['config']['chat_template_jinja']
    other=json.loads((REF/'hf/gemma-3n-E4B-it/api-model.json').read_text(encoding='utf8'))['config']['chat_template_jinja']
    assert template == other
    renderer=jinja2.Environment(undefined=jinja2.StrictUndefined).from_string(template)
    def run(messages):
        return renderer.render(messages=messages,bos_token='<bos>',add_generation_prompt=True,raise_exception=fail)
    simple=run([dict(role='user',content='解释向量')])
    system=run([dict(role='system',content='请用中文。'),dict(role='user',content='解释向量'),dict(role='assistant',content='向量是一组数。'),dict(role='user',content='举例')])
    multimodal=run([dict(role='user',content=[dict(type='image'),dict(type='audio'),dict(type='text',text='说明内容')])])
    assert '<start_of_turn>system' not in system and 'user\n请用中文。\n\n解释向量' in system
    assert '<image_soft_token><audio_soft_token>' in multimodal
    try:run([dict(role='user',content='一'),dict(role='user',content='二')])
    except ValueError as e:error=str(e)
    else:raise AssertionError('Expected invalid role-order error')
    return dict(jinja2_version=jinja2.__version__, template_sha256=hashlib.sha256(template.encode()).hexdigest(),
                identical_E2_E4=True,simple=simple,system_and_multiturn=system,multimodal=multimodal,
                invalid_order_error=error,caveat='String rendering only; no tokenizer IDs, model output, or audio/video preprocessing.')


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--output',type=Path);args=parser.parse_args()
    rows=list(csv.DictReader((REF/'slicing/configs.csv').open(encoding='utf8',newline='')))
    counts=[]
    for row in rows:
        widths=integer_expression(ast.parse(row['FFN Hidden Dims'],mode='eval').body)
        skipped=integer_expression(ast.parse(row['Layers Skipped'] or '[]',mode='eval').body)
        assert len(widths)==int(row['# Layers'])==35-len(skipped)
        assert not ({18,19} & set(skipped))
        old=count_text(widths,omit_shared_kv=False);new=count_text(widths,omit_shared_kv=True)
        counts.append(dict(name=row['name'],widths=widths,skipped=skipped,
                           reported_effective_B=row['# Effective Params (B)'],reported_MMLU_PT=row['MMLU PT accuracy'],
                           historical_all_kv=old,current_omits_unused_shared_kv=new))
    e2=counts[1]['historical_all_kv'];e4=counts[0]['historical_all_kv']
    assert e2['text_total']==4456156768 and e2['core_excluding_both_embedding_tables']==1905495648
    assert e4['core_excluding_both_embedding_tables']==3980491248
    metadata=[]
    for name in ['gemma-3n-E2B','gemma-3n-E4B','gemma-3n-E2B-it','gemma-3n-E4B-it']:
        item=json.loads((REF/'hf'/name/'api-model.json').read_text(encoding='utf8'))
        metadata.append(dict(model=name,commit=item['sha'],safetensors=item['safetensors'],
                             bf16_weight_only_GiB=item['safetensors']['total']*2/(2**30)))
    # Pure CPU storage example explains why view.numel is not allocator memory.
    import torch
    base=torch.zeros((1,2,32,4),dtype=torch.float32); view=base[:,:,-7:,:]
    storage=dict(view_numel_bytes=view.numel()*view.element_size(),
                 backing_storage_bytes=view.untyped_storage().nbytes(),
                 clone_storage_bytes=view.clone().untyped_storage().nbytes())
    assert storage['backing_storage_bytes']>storage['view_numel_bytes']==storage['clone_storage_bytes']
    report=dict(python=platform.python_version(),torch=torch.__version__,device='cpu',
                scope='arithmetic, illustrative tiny arrays and template rendering; no weights or model inference',
                source_program_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                slicing_rows=counts,public_hf_metadata=metadata,
                notebook_total_comment=5976833408,
                notebook_minus_public_E2=5976833408-metadata[0]['safetensors']['total'],
                E2_main_embedding_minus_that_difference=e2['terms']['main_embedding']-(5976833408-metadata[0]['safetensors']['total']),
                shared_unattributed_nontext_remainder=metadata[0]['safetensors']['total']-e2['text_total'],
                tiny_ffn=tiny_ffn(),tiny_ple=tiny_ple(),
                cache=[cache_account(30),cache_account(35)],storage_view_example=storage,
                audio=dict(sample_rate=16000,max_samples=480000,max_seconds=30,
                           hop_ms=10,time_conv_stride=4,final_subsampling=4,
                           approximate_ms_per_token=10*4*4,rate_per_second=1000/(10*4*4),
                           processor_reserved_tokens=188),templates=template_probe())
    text=json.dumps(report,ensure_ascii=False,indent=2)+'\n'
    if args.output:
        with args.output.open('x',encoding='utf8') as f:f.write(text)
        print(args.output)
    else:print(text)


if __name__=='__main__':main()
