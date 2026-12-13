"""Count wrapper depth, object replacements and actual changes using CPU-only random weights."""
from hashlib import sha256
import json
import os
from pathlib import Path
import platform

os.environ.update(USE_TORCH='1', USE_TF='0', USE_FLAX='0', HF_HUB_OFFLINE='1', TRANSFORMERS_OFFLINE='1',
                  HF_HUB_DISABLE_TELEMETRY='1', OMP_NUM_THREADS='1', MKL_NUM_THREADS='1', TOKENIZERS_PARALLELISM='false')
import accelerate
import peft
from peft import LoraConfig, TaskType, get_peft_model
import torch
import transformers
from transformers import LlamaConfig, LlamaForCausalLM

OUT = Path('.references/self-internlm-20261214')


def attach(model):
    config = LoraConfig(task_type=TaskType.CAUSAL_LM, target_modules=['q_proj', 'k_proj', 'v_proj', 'o_proj'],
                        inference_mode=False, r=8, lora_alpha=32, lora_dropout=0.1)
    return get_peft_model(model, config)


def params(model):
    return [p for p in model.parameters() if p.requires_grad]


def inspect(model):
    tensors = params(model)
    return dict(wrappers=str(model).count('PeftModelForCausalLM('), tensors=len(tensors),
                trainable=sum(p.numel() for p in tensors), total=sum(p.numel() for p in model.parameters()))


def step(model, optimizer, ids):
    model.zero_grad(set_to_none=True)
    optimizer.zero_grad(set_to_none=True)
    active = params(model)
    before = [p.detach().clone() for p in active]
    result = model(input_ids=ids, labels=ids)
    assert torch.isfinite(result.loss)
    result.loss.backward()
    nonzero = sum(int(p.grad is not None and p.grad.abs().max() > 0) for p in active)
    assert nonzero > 0
    optimizer.step()
    changed = sum(not torch.equal(b, p.detach()) for p, b in zip(active, before))
    return dict(active_with_nonzero_grad=nonzero, active_changed=changed)


def experiment(repeat):
    torch.manual_seed(23)
    cfg = LlamaConfig(hidden_size=64, num_attention_heads=16, num_key_value_heads=1,
                      intermediate_size=128, num_hidden_layers=2, max_position_embeddings=64,
                      vocab_size=40, tie_word_embeddings=False, use_cache=False, attn_implementation='eager')
    base = LlamaForCausalLM(cfg).float().cpu().train()
    ids = torch.tensor([[1, 9, 14, 16, 32, 27, 2]])
    net = attach(base)
    optimizer = torch.optim.SGD(params(net), lr=0.01)
    first = inspect(net)
    update = step(net, optimizer, ids)
    assert update['active_changed'] > 0
    if repeat:
        net = attach(net)
    second = inspect(net)
    tracked = {id(p) for group in optimizer.param_groups for p in group['params']}
    shared = sum(id(p) in tracked for p in params(net))
    old = step(net, optimizer, ids)
    rebuilt = step(net, torch.optim.SGD(params(net), lr=0.01), ids)
    assert rebuilt['active_changed'] > 0
    return dict(repeat=repeat, before=first, after=second, matched=shared, initial_step=update,
                original_optimizer=old, fresh_optimizer=rebuilt)


def main():
    if not __debug__:
        raise RuntimeError('Enable assertions')
    torch.set_num_threads(1)
    base, repeat = experiment(False), experiment(True)
    assert base['before'] == repeat['before'] and base['matched'] == 16
    assert repeat['after']['wrappers'] == 2 and repeat['after']['trainable'] == 6272
    assert repeat['matched'] == 0 and repeat['original_optimizer']['active_changed'] == 0
    assert base['original_optimizer']['active_changed'] > 0
    report = dict(versions=dict(python=platform.python_version(), torch=torch.__version__, peft=peft.__version__,
                                transformers=transformers.__version__, accelerate=accelerate.__version__),
                  seed=23, dtype='float32', pretrained=False, control=base, repeated=repeat,
                  script=sha256(Path(__file__).read_bytes()).hexdigest())
    OUT.mkdir(exist_ok=True, parents=True)
    (OUT/'optimizer.json').write_bytes((json.dumps(report, indent=2)+'\n').encode())
    print(report)


if __name__ == '__main__':
    main()
