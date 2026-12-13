"""Account for varying widths on meta and test a direct read of a tied embedding on CPU."""
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
from copy import deepcopy
import tempfile

os.environ.update(USE_TORCH='1', USE_TF='0', USE_FLAX='0', HF_HUB_OFFLINE='1', TRANSFORMERS_OFFLINE='1',
                  HF_HUB_DISABLE_TELEMETRY='1', OMP_NUM_THREADS='1', MKL_NUM_THREADS='1')
import accelerate
import numpy as np
import peft
import torch
from torch import nn
from torch.nn import functional as F
import transformers as tr

HERE = Path('.references/self-openelm-20261214')
TARGETS = ['token_embeddings','qkv_proj','out_proj','proj_1','proj_2']


def rounded(value, divisor):
    units = max(1,int(value / divisor + .5))
    return (units + int(units * divisor < value * .9))*divisor


class ProjectionSet(tr.PreTrainedModel):
    config_class = tr.PretrainedConfig

    def __init__(self, config, spec):
        super().__init__(config)
        d = spec['model_dim']
        self.transformer = nn.Module()
        self.transformer.token_embeddings = nn.Embedding(spec['vocab_size'],d)
        self.transformer.norm = nn.LayerNorm(d, bias=False)
        self.transformer.layers = nn.ModuleList()
        self.summary = []
        depth, head = spec['num_transformer_layers'], spec['head_dim']
        for i,m in enumerate(np.linspace(*spec['qkv_multipliers'],num=depth)):
            q = rounded(round(m,2)*d,head*spec['num_gqa_groups'])
            k = q // spec['num_gqa_groups']
            assert q == spec['num_query_heads'][i]*head and k == spec['num_kv_heads'][i]*head
            h = rounded(d*spec['ffn_multipliers'][i], spec['ffn_dim_divisor'])
            layer = nn.Module()
            layer.attn = nn.Module()
            layer.ffn = nn.Module()
            layer.attn_norm = nn.LayerNorm(d, bias=False)
            layer.ffn_norm = nn.LayerNorm(d, bias=False)
            layer.attn.q_norm = nn.LayerNorm(head,bias=False)
            layer.attn.k_norm = nn.LayerNorm(head,bias=False)
            layer.attn.qkv_proj = nn.Linear(d,q+2*k,bias=False)
            layer.attn.out_proj = nn.Linear(q,d,bias=False)
            layer.ffn.proj_1 = nn.Linear(d,2*h,bias=False)
            layer.ffn.proj_2 = nn.Linear(h,d,bias=False)
            self.transformer.layers.append(layer)
            self.summary.append([q,k,h])

    def get_input_embeddings(self):
        return self.transformer.token_embeddings


def count():
    raw = (HERE/'config.json').read_bytes()
    assert sha256(raw).hexdigest() == '926bb9d91ed37b4564bb70646f53ad43731048d8c8b5d75a1ae8c0ee67c30a03'
    spec = json.loads(raw)
    index = json.loads((HERE/'model.safetensors.index.json').read_bytes())
    with torch.device('meta'):
        m = ProjectionSet(tr.PretrainedConfig(),spec)
        assert set(m.state_dict()) == set(index['weight_map'])
        base = sum(p.numel() for p in m.parameters())
        assert base*2 == index['metadata']['total_size']
        args = peft.LoraConfig(task_type=peft.TaskType.CAUSAL_LM, target_modules=TARGETS,
                               r=32, lora_alpha=32, lora_dropout=.1)
        wrapped = peft.get_peft_model(m,args)
        trainable, total = wrapped.get_nb_trainable_parameters()
    assert all(p.device.type=='meta' for p in wrapped.parameters())
    assert (trainable,total) == (45883392,3082530816)
    return dict(base=base,total=total,trainable=trainable,trainable_tensors=sum(
        int(p.requires_grad) for p in wrapped.parameters()), shapes=m.summary)


class Shared(tr.PreTrainedModel):
    config_class = tr.PretrainedConfig

    def __init__(self, config):
        super().__init__(config)
        self.token_embeddings = nn.Embedding(11,4)
        self.proj_1 = nn.Linear(4,4,bias=False)

    def get_input_embeddings(self):
        return self.token_embeddings

    def forward(self, input_ids=None, **unused):
        x = self.token_embeddings(input_ids)
        h = self.proj_1(x)
        return x, h, F.linear(h, self.token_embeddings.weight)


def contrast(target):
    torch.manual_seed(17)
    base = Shared(tr.PretrainedConfig(vocab_size=11))
    pristine = deepcopy(base)
    ids = torch.tensor([[2,3,5,7]])
    cfg = peft.LoraConfig(task_type=peft.TaskType.CAUSAL_LM,target_modules=[target],
                         r=2,lora_alpha=2,lora_dropout=.1)
    model = peft.get_peft_model(base,cfg)
    opt = torch.optim.SGD([p for p in model.parameters() if p.requires_grad],lr=.125)
    model.train()
    for _ in range(2):
        opt.zero_grad(set_to_none=True)
        logits = model(input_ids=ids)[-1]
        loss = F.cross_entropy(logits[0],torch.tensor([3,5,7,9]))
        loss.backward()
        opt.step()
    model.eval()
    with torch.no_grad(), tempfile.TemporaryDirectory() as tmp:
        before = model(input_ids=ids)
        table = base.token_embeddings
        weight = table.weight.clone()
        if target=='token_embeddings':
            assert torch.equal(weight,pristine.token_embeddings.weight)
            delta = table.get_delta_weight('default')
            assert delta.abs().max()>0
        model.save_pretrained(tmp, safe_serialization=True, save_embedding_layers=False)
        replica = peft.PeftModel.from_pretrained(pristine,tmp,local_files_only=True).eval()
        reload_out = replica(input_ids=ids)
        assert all(torch.equal(a,b) for a,b in zip(before,reload_out))
        plain = model.merge_and_unload().eval()
        after = plain(input_ids=ids)
        changes = [float((a-b).abs().max()) for a,b in zip(before,after)]
        if target=='token_embeddings':
            assert torch.equal(plain.token_embeddings.weight,weight+delta)
            assert torch.allclose(after[-1]-before[-1],F.linear(before[1],delta),atol=2e-6,rtol=0)
            assert changes[2] > 1e-4
        else:
            assert torch.equal(plain.token_embeddings.weight,weight)
            assert changes[2] < 2e-6
        assert max(changes[:2]) < 2e-6
    return dict(target=target, reload_equal=True, merge_max_delta=changes)


def main():
    torch.set_num_threads(1)
    assert (tr.__version__,peft.__version__,accelerate.__version__) == ('4.42.4','0.11.1','0.33.0')
    report = dict(driver=sha256(Path(__file__).read_bytes()).hexdigest(),python=platform.python_version(),
                  torch=torch.__version__, transformers=tr.__version__,peft=peft.__version__,
                  accelerate=accelerate.__version__,numpy=np.__version__,counts=count(),
                  experiments=[contrast(n) for n in ['token_embeddings','proj_1']])
    print(report['counts']['trainable'],report['experiments'])
    (HERE/'cpu.json').write_bytes((json.dumps(report,indent=2)+'\n').encode())


if __name__ == '__main__':
    main()
