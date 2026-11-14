"""Compare batched incremental logits with complete prefixes for two tiny untrained Granite stacks."""
from hashlib import sha256
import inspect
import json
from pathlib import Path

import torch
from transformers.models.granitemoehybrid.configuration_granitemoehybrid import GraniteMoeHybridConfig
from transformers.models.granitemoehybrid.modeling_granitemoehybrid import (
    GraniteMoeHybridForCausalLM, HybridMambaAttentionDynamicCache,
)

HERE = Path(__file__).resolve().parent
manifest = json.loads((HERE.parent/'manifests/granite4-20261114.json').read_bytes())
for cls in (GraniteMoeHybridConfig,GraniteMoeHybridForCausalLM):
    f = Path(inspect.getfile(cls))
    expected = next(r['sha256'] for r in manifest['sources'] if r['file']==f.name)
    assert sha256(f.read_bytes().replace(b'\r\n',b'\n')).hexdigest()==expected

torch.set_num_threads(1)
cases = []
with torch.inference_mode():
    for expert_count in (0,4):
        torch.manual_seed(174)
        cfg = GraniteMoeHybridConfig(vocab_size=32,hidden_size=32,num_hidden_layers=3,
            layer_types=['mamba','attention','mamba'],num_attention_heads=4,num_key_value_heads=2,
            mamba_expand=2,mamba_n_heads=4,mamba_d_head=16,mamba_d_state=8,
            mamba_n_groups=1,mamba_d_conv=4,mamba_chunk_size=4,
            num_local_experts=expert_count,num_experts_per_tok=2 if expert_count else 0,
            intermediate_size=32,shared_intermediate_size=32,position_embedding_type='nope',
            pad_token_id=0,bos_token_id=1,eos_token_id=2)
        cfg._attn_implementation='eager'
        model = GraniteMoeHybridForCausalLM(cfg).eval()
        ids = torch.tensor([[1,7,8],[1,9,11]])
        base = model(ids,use_cache=False).logits
        # Compare a direct fresh-cache call with the actual generation input helper.
        fresh = HybridMambaAttentionDynamicCache(cfg,2,dtype=torch.float32,device='cpu')
        initial_length = fresh.get_seq_length()
        implicit = model(ids,past_key_values=fresh,use_cache=True).logits
        prepared = model.prepare_inputs_for_generation(ids, attention_mask=torch.ones_like(ids),
                    cache_position=torch.arange(ids.shape[1]), use_cache=True)
        cache = prepared['past_key_values']
        pref = model(**prepared).logits
        torch.testing.assert_close(pref,base,rtol=1e-4,atol=1e-5)
        steps = []
        for reorder, added in [(False,[4,5]),(True,[6,7]),(False,[3,3])]:
            if reorder:
                order = torch.tensor([1,0])
                cache.reorder_cache(order)
                ids = ids.index_select(0,order)
            next_ids = torch.tensor(added)[:,None]
            ids = torch.cat((ids,next_ids),dim=1)
            full = model(ids,use_cache=False).logits[:,-1]
            inputs = model.prepare_inputs_for_generation(ids, attention_mask=torch.ones_like(ids),
                cache_position=torch.tensor([ids.shape[1]-1]), past_key_values=cache,use_cache=True)
            assert torch.equal(inputs['input_ids'],next_ids)
            last = model(**inputs).logits[:,-1]
            torch.testing.assert_close(last,full,rtol=1e-4,atol=1e-5)
            assert last.argmax(-1).tolist()==full.argmax(-1).tolist()
            steps.append(dict(tokens=ids.shape[1],reordered=reorder,
                              max_abs_error=(last-full).abs().max().item(),argmax=full.argmax(-1).tolist()))
        cases.append(dict(experts=expert_count,parameters=sum(p.numel() for p in model.parameters()),
            fresh_cache_length=initial_length,direct_implicit_position_difference=(implicit-base).abs().max().item(),
            prepared_prefill_difference=(pref-base).abs().max().item(),steps=steps))
report = dict(scope='Untrained 3-layer synthetic models, seed 174, CPU float32; not official weights or generation quality.',
              torch=torch.__version__,source_commit=manifest['transformers_commit'],cases=cases)
(HERE/'decoder-results.json').write_bytes((json.dumps(report,indent=2)+'\n').encode())
print('Matched incremental and full-prefix logits for dense and MoE tiny models, including reordered requests.')
