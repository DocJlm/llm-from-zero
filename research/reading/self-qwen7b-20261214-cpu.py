"""Tiny independent model with a chat method that calls self.generate. All tensors on CPU."""
from hashlib import sha256
import json
import os
from pathlib import Path
import platform

os.environ.update(USE_TORCH='1', USE_TF='0', USE_FLAX='0', HF_HUB_OFFLINE='1', TRANSFORMERS_OFFLINE='1',
                  HF_HUB_DISABLE_TELEMETRY='1', OMP_NUM_THREADS='1', MKL_NUM_THREADS='1', TOKENIZERS_PARALLELISM='false')
import setuptools
import torch
import warnings
import transformers as tr
import peft
import accelerate
from torch import nn
from peft import PromptEncoderConfig, PromptEncoderReparameterizationType

HERE = Path('.references/self-qwen7b-20261214')
IDS = torch.tensor([[1,5,7,11]])
MASK = torch.ones_like(IDS)


class Mini(tr.LlamaForCausalLM):
    def chat(self, tokens):
        return self.generate(input_ids=tokens, attention_mask=MASK, max_new_tokens=1, do_sample=False,
                             return_dict_in_generate=True, output_scores=True)


def experiment(kind):
    torch.manual_seed(83)
    backbone = Mini(tr.LlamaConfig(hidden_size=16, intermediate_size=32, num_hidden_layers=2,
                                  num_attention_heads=2, num_key_value_heads=2, max_position_embeddings=64,
                                  vocab_size=43, pad_token_id=0, bos_token_id=1, eos_token_id=2))
    reference = backbone.eval().chat(IDS).scores[0].clone()
    if kind=='prompt':
        config = PromptEncoderConfig(task_type=peft.TaskType.CAUSAL_LM,num_virtual_tokens=10,
                                     encoder_reparameterization_type=PromptEncoderReparameterizationType.MLP,
                                     encoder_dropout=.1,encoder_num_layers=5,encoder_hidden_size=12)
        with warnings.catch_warnings(record=True) as seen:
            model = peft.get_peft_model(backbone,config)
        assert any('encoder_num_layers' in str(m.message) for m in seen)
    elif kind=='lora':
        config = peft.LoraConfig(task_type=peft.TaskType.CAUSAL_LM,r=8,lora_alpha=32,lora_dropout=.1,
                                 target_modules=['q_proj','v_proj'])
        model = peft.get_peft_model(backbone,config)
    else:
        model = backbone
    length = []
    def track(module,args,kw):
        x = kw['inputs_embeds'] if kw.get('inputs_embeds') is not None else kw['input_ids']
        length.append(x.shape[1])
    # The LoRA wrapper can call the outer forward directly, bypassing its module hooks.
    handle = backbone.model.register_forward_pre_hook(track, with_kwargs=True)
    enc = model.prompt_encoder['default'] if kind=='prompt' else None
    layers = [type(m).__name__ for m in enc.modules() if isinstance(m,(nn.Linear,nn.Dropout,nn.ReLU))] if enc else []
    if enc:
        assert layers==['Linear','ReLU','Linear','ReLU','Linear']
    active = {k:v for k,v in model.named_parameters() if v.requires_grad}
    optimizer = torch.optim.SGD(active.values(),lr=.05)
    model.train()
    optimizer.zero_grad(set_to_none=True)
    out = model(input_ids=IDS,attention_mask=MASK,labels=IDS.clone())
    assert torch.isfinite(out.loss)
    out.loss.backward()
    nonzero = [k for k,v in active.items() if v.grad is not None and torch.count_nonzero(v.grad)]
    assert nonzero
    optimizer.step()
    model.eval()
    with torch.no_grad():
        first = model.chat(IDS).scores[0]
        direct = model.generate(input_ids=IDS,attention_mask=MASK,max_new_tokens=1,do_sample=False,
                                return_dict_in_generate=True,output_scores=True).scores[0]
        again = model.chat(IDS).scores[0]
    handle.remove()
    assert model.chat.__self__ is backbone and torch.equal(first,again)
    diff = float((first-direct).abs().max())
    if kind=='prompt':
        assert length == [14,4,14,4] and diff>0 and torch.equal(first,reference)
    else:
        assert length==[4]*4 and diff==0 and not torch.equal(first,reference)
    return dict(kind=kind, trainable=sum(p.numel() for p in active.values()), tensors=len(active),
                nonzero=len(nonzero), lengths=length, encoder_layers=layers, max_chat_generate_difference=diff,
                chat_same_as_initial=torch.equal(first,reference), chat_bound_to_base=True)


def main():
    torch.set_num_threads(1)
    assert (tr.__version__, peft.__version__,accelerate.__version__)==('4.35.2','0.4.0','0.20.3')
    report = dict(driver=sha256(Path(__file__).read_bytes()).hexdigest(),python=platform.python_version(),
                  torch=torch.__version__, peft=peft.__version__, transformers=tr.__version__,
                  accelerate=accelerate.__version__,trials=[experiment(k) for k in ['full','lora','prompt']])
    print(report['trials'])
    (HERE/'cpu.json').write_bytes((json.dumps(report,indent=2)+'\n').encode())


if __name__=='__main__':
    main()
