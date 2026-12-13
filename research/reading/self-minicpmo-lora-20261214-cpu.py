"""Small offline PEFT probe. No MiniCPM weights, remote classes or upstream scripts."""
from hashlib import sha256
import json
import os
from pathlib import Path
import platform

os.environ.update(USE_TORCH='1', USE_TF='0', USE_FLAX='0', HF_HUB_OFFLINE='1', TRANSFORMERS_OFFLINE='1',
                  HF_HUB_DISABLE_TELEMETRY='1', OMP_NUM_THREADS='1', MKL_NUM_THREADS='1', TOKENIZERS_PARALLELISM='false')
import torch
from copy import deepcopy
import re
import tempfile
import accelerate
import peft
import tokenizers
import transformers as tr
from safetensors.torch import load_file
from torch import nn
from torch.nn import functional as F

OUT = Path('.references/self-minicpmo-lora-20261214')
PATTERN = r'llm\..*layers\.\d+\.self_attn\.(q_proj|k_proj|v_proj|o_proj)'
PINS = {
    'config.json': '917813ee571faf0447669b6b3549c8357c583141b5e4a8be1bcf9cc800a7c8cf',
    'model.safetensors.index.json': '6922f68aa0712c4dec330a2bcd90bf61ee50257e09d3c9aff05e62c5d20d88c5',
    'modeling_minicpmo.py': '12f7d91b5ba380ec23ce472fd1870a3983d97e3cd93ca733cf5db8cbdded126b',
    'tokenizer.json': 'e035c20fe6e2600ac2e92c828b859062e68d09d2ba93d83c8b851772fd978666',
    'tokenizer_config.json': '8816dde110010310ceeaa1412a1f532744cd96efd3e97d473dd031861aa98dd5',
    'tokenization_minicpmo_fast.py': '6b9393bab49d4843fbf7ffdced7d58ebbfc5269c3876721a4e9f6090021d990b',
    'special_tokens_map.json': '0526a61b2569cb82e44fc2220a9781865e2bdcdc7ba186071a0a809d5514c4c9',
}


class Tiny(tr.PreTrainedModel):
    config_class = tr.Qwen2Config

    def __init__(self, cfg):
        super().__init__(cfg)
        self.llm = tr.Qwen2ForCausalLM(cfg)
        self.vpm = nn.Linear(3, 16)
        self.resampler = nn.Linear(16, 16)

    def get_input_embeddings(self):
        return self.llm.get_input_embeddings()

    def forward(self, data, **kwargs):
        word = self.llm.model.embed_tokens(data['tokens'])
        pic = self.resampler(torch.tanh(self.vpm(data['picture'])))
        mixed = torch.cat((pic[:, None, :], word), dim=1)
        return self.llm(inputs_embeds=mixed, use_cache=False).logits


def category(name):
    return next((s for s in ('vpm', 'resampler', 'embed_tokens', 'lora_A', 'lora_B') if s in name), 'other')


def grouped(keys):
    out = {}
    for k in keys:
        label = category(k)
        out[label] = out.get(label, 0)+1
    return out


def run(vision, pass_list, reopen=False):
    torch.manual_seed(71)
    cfg = tr.Qwen2Config(vocab_size=40, hidden_size=16, num_hidden_layers=2, num_attention_heads=4,
                         num_key_value_heads=2, intermediate_size=32, max_position_embeddings=64,
                         tie_word_embeddings=False)
    model = Tiny(cfg)
    fresh = deepcopy(model)
    if not vision:
        model.vpm.requires_grad_(False)
    model.llm.requires_grad_(False)
    names = ['embed_tokens','resampler'] + (['vpm'] if vision else [])
    before = grouped(k for k,p in model.named_parameters() if p.requires_grad)
    kw = dict(modules_to_save=names) if pass_list else {}
    adapter = peft.LoraConfig(r=64, lora_alpha=16, lora_dropout=.1, target_modules=PATTERN, **kw)
    m = peft.get_peft_model(model, adapter)
    m.enable_input_require_grads()
    if reopen:
        m.base_model.model.vpm.requires_grad_(True)
    active = {k:p for k,p in m.named_parameters() if p.requires_grad}
    initial = {k:p.detach().clone() for k,p in m.named_parameters()}
    opt = torch.optim.SGD(active.values(), lr=.1)
    batch = dict(tokens=torch.tensor([[4,9,11,14,19], [3,8,15,20,13]]),
                 picture=torch.tensor([[.2,.6,-.7],[.9,-.3,.1]]))
    target = torch.tensor([[-100,-100,11,14,19,-100],[-100,-100,15,20,13,-100]])
    torch.manual_seed(73)
    steps = []
    m.train()
    for _ in range(2):
        opt.zero_grad(set_to_none=True)
        with m._enable_peft_forward_hooks(**batch):
            logits = m.base_model(data=batch, use_cache=False)
        loss = F.cross_entropy(logits.flatten(0,1),target.flatten())
        assert torch.isfinite(loss)
        loss.backward()
        grads = [k for k,p in m.named_parameters() if p.grad is not None and p.grad.abs().max().item() > 0]
        prev = {k:p.detach().clone() for k,p in active.items()}
        opt.step()
        changed = [k for k,p in active.items() if not torch.equal(prev[k], p)]
        steps.append(dict(nonzero=grouped(grads),changed=grouped(changed)))
    total = [k for k,p in m.named_parameters() if not torch.equal(initial[k],p)]
    assert set(total) <= active.keys()
    m.eval()
    with torch.no_grad():
        expected = m(data=batch)
    with tempfile.TemporaryDirectory() as path:
        m.save_pretrained(path, safe_serialization=True)
        tensors = load_file(str(Path(path)/'adapter_model.safetensors'))
        saved = json.loads((Path(path)/'adapter_config.json').read_bytes())
        loaded = peft.PeftModel.from_pretrained(fresh,path,local_files_only=True).eval()
        with torch.no_grad():
            observed = loaded(data=batch)
            if reopen:
                loaded.base_model.model.vpm.load_state_dict(m.base_model.model.vpm.state_dict())
            recovered = loaded(data=batch)
    error = float((expected-observed).abs().max())
    assert torch.equal(recovered, expected)
    assert (error == 0.0) == (not reopen)
    assert grouped(active).get('vpm',0) == 2*int(reopen or (vision and pass_list))
    assert grouped(tensors).get('vpm',0) == 2*int(vision and pass_list)
    assert grouped(tensors)['lora_A'] == grouped(tensors)['lora_B'] == 8
    return dict(vision=vision, passed=pass_list, reopened=reopen, before=before, active=grouped(active),
                trainable=sum(p.numel() for p in active.values()), steps=steps, changed=grouped(total),
                saved=grouped(tensors), modules=saved['modules_to_save'], keys=sorted(tensors), max_error=error,
                after_vpm_restore=float((expected-recovered).abs().max()) if reopen else None)


def boundary():
    config = json.loads((OUT/'tokenizer_config.json').read_bytes())
    tok = tr.Qwen2TokenizerFast(tokenizer_file=str(OUT/'tokenizer.json'), chat_template=config['chat_template'],
                                eos_token=config['eos_token'], bos_token=config['bos_token'],
                                pad_token=config['pad_token'])
    msg = [dict(role='user',content='写一个式子'),dict(role='assistant',content='x+1')]
    ids = tok.apply_chat_template(msg, tokenize=True, add_generation_prompt=False)
    start, role, end = tok.convert_tokens_to_ids(['<|im_start|>', 'assistant', '<|im_end|>'])
    pos, = [i for i in range(1,len(ids)) if ids[i-1:i+1] == [start,role]]
    stop = ids.index(end,pos+2)
    assert ids[stop+1:] == [198] and ids[pos+1] == 198 and end == tok.eos_token_id
    answer = [pos < i <= stop for i in range(len(ids))]
    labels = [-100]*len(ids)
    for i in range(1, len(ids)):
        if answer[i]:
            labels[i-1] = ids[i]
        elif answer[i-1]:
            labels[i-1] = tok.eos_token_id
    valid = [(i,n) for i,n in enumerate(labels) if n != -100]
    assert valid[-1][1] == valid[-2][1] == end
    return dict(input_ids=ids, pre_shifted=valid, decoded=tok.decode([v for i,v in valid]),
                positions_after_content=[stop-1,stop])


def main():
    torch.set_num_threads(1)
    assert tr.__version__ == '4.44.2' and peft.__version__ == '0.12.0' and accelerate.__version__ == '1.0.1'
    for name,h in PINS.items():
        assert sha256((OUT/name).read_bytes()).hexdigest() == h
    sizes = json.loads((OUT/'model.safetensors.index.json').read_bytes())['weight_map']
    matches = [k for k in sizes if k.endswith('.weight') and re.fullmatch(PATTERN,k[:-7])]
    assert len(matches) == 112
    cases = [run(False, False), run(True, False), run(False, True), run(True, True), run(True, False, True)]
    for k in ('active','steps','keys','trainable'):
        assert cases[0][k] == cases[1][k]
    result = dict(script=sha256(Path(__file__).read_bytes()).hexdigest(), python=platform.python_version(),
                  peft=peft.__version__, transformers=tr.__version__, accelerate=accelerate.__version__,
                  torch=torch.__version__, tokenizers=tokenizers.__version__, inputs=PINS, pattern=PATTERN,
                  matched=len(matches), boundary=boundary(), cases=cases)
    (OUT/'result.json').write_bytes((json.dumps(result,ensure_ascii=False,indent=2)+'\n').encode())
    print(result['boundary'])
    for case in cases:
        print(case['active'],case['saved'],case['max_error'])


if __name__ == '__main__':
    main()
