"""CPU-only Gemma mask tests using tiny random weights and hand-written input IDs."""
from hashlib import sha256
import json
import os
from pathlib import Path
import platform

os.environ.update(USE_TORCH='1', USE_TF='0', USE_FLAX='0', HF_HUB_OFFLINE='1', TRANSFORMERS_OFFLINE='1',
                  HF_HUB_DISABLE_TELEMETRY='1', OMP_NUM_THREADS='1', MKL_NUM_THREADS='1', TOKENIZERS_PARALLELISM='false')
import torch
import tokenizers
from tokenizers.models import WordLevel
import transformers
from transformers import DataCollatorForSeq2Seq, GemmaConfig, GemmaForCausalLM, PreTrainedTokenizerFast

OUT = Path('.references/self-gemma-masks-20261214')
LIMIT = 384
SHORT = [2, 5, 7, 9, 11]
LONG = [2, 6, 8, 10, 12, 14, 16]


def tiny(impl):
    torch.manual_seed(17)
    config = GemmaConfig(vocab_size=32, hidden_size=16, intermediate_size=32,
                         num_hidden_layers=2, num_attention_heads=2, num_key_value_heads=1,
                         head_dim=8, max_position_embeddings=512, pad_token_id=0, bos_token_id=2, eos_token_id=1,
                         attn_implementation=impl, use_cache=False, attention_dropout=0.0)
    net = GemmaForCausalLM(config).cpu().train()
    assert net.config._attn_implementation == impl
    return net


def feature(items, extra):
    # Preserve the tutorial's strict > comparison and its extra mask entry.
    inputs = list(items)
    labels = [-100, -100] + inputs[2:]
    mask = [1]*(len(inputs)+extra)
    if len(inputs) > LIMIT:
        inputs, mask, labels = inputs[:LIMIT], mask[:LIMIT], labels[:LIMIT]
    return dict(input_ids=inputs, attention_mask=mask, labels=labels)


def collate(items, side, extra):
    # IDs are supplied explicitly. This miniature tokenizer only pads the rows.
    lexicon = {'<pad>': 0, '<eos>': 1, '<bos>': 2, '<unk>': 3}
    t = PreTrainedTokenizerFast(tokenizer_object=tokenizers.Tokenizer(WordLevel(lexicon, unk_token='<unk>')),
                                pad_token='<pad>', eos_token='<eos>', bos_token='<bos>', padding_side=side)
    pack = DataCollatorForSeq2Seq(t, padding=True, return_tensors='pt')
    return pack([feature(ids, extra) for ids in items])


def step(net, batch):
    net.zero_grad(set_to_none=True)
    result = net(**batch)
    assert torch.isfinite(result.loss)
    result.loss.backward()
    grads = torch.cat([p.grad.detach().flatten() for p in net.parameters() if p.grad is not None])
    assert torch.isfinite(grads).all() and grads.abs().sum() > 0
    valid = batch['labels'][:, 1:] != -100
    predictions = result.logits.detach()[:, :-1][valid]
    return result.loss.item(), predictions, grads


def compare(side, impl):
    net = tiny(impl)
    good, bad = [collate([SHORT, LONG], side, e) for e in (0, 1)]
    assert good['input_ids'].shape == bad['input_ids'].shape == (2, 7)
    assert good['attention_mask'].shape == (2, 7) and bad['attention_mask'].shape == (2, 8)
    assert torch.equal(good['labels'], bad['labels'])
    a, b = step(net, good), step(net, bad)
    assert a[1].shape == (8, 32)
    diffs = [abs(a[0]-b[0]), (a[1]-b[1]).abs().max().item(), (a[2]-b[2]).abs().max().item()]
    assert max(diffs) < 1e-6
    return dict(side=side, backend=impl, good_mask=good['attention_mask'].tolist(),
                extra_mask=bad['attention_mask'].tolist(), supervised=8, max_diffs=diffs)


def edges(side):
    tests = []
    for lengths in [(5, 384), (5, 385), (384, 385), (385, 386)]:
        items = [[2]*n for n in lengths]
        for extra in [0, 1]:
            expected = extra and min(lengths) <= LIMIT < max(lengths)
            try:
                batch = collate(items, side, extra)
            except ValueError as exc:
                assert expected and 'attention_mask' in str(exc), str(exc)[:450]
                status = 'ValueError: attention_mask'
            else:
                assert not expected and batch['input_ids'].shape == batch['labels'].shape == (2, LIMIT)
                status = batch['attention_mask'].size(1)
                assert status == LIMIT + (extra if max(lengths) <= LIMIT else 0)
            tests.append(dict(side=side, lengths=lengths, extra=extra, result=status))
    return tests


def main():
    if not __debug__:
        raise RuntimeError('Enable assertions')
    torch.set_num_threads(1)
    versions = dict(python=platform.python_version(), torch=torch.__version__,
                    transformers=transformers.__version__, tokenizers=tokenizers.__version__)
    comparisons = [compare(s, b) for s in ['left', 'right'] for b in ['eager', 'sdpa']]
    tests = edges('left') + edges('right')
    report = dict(script=sha256(Path(__file__).read_bytes()).hexdigest(), versions=versions,
                  comparisons=comparisons, boundary_cases=tests, seed=17, dtype='float32',
                  optimizer_updates=0, weights_downloaded=False)
    OUT.mkdir(exist_ok=True, parents=True)
    file = OUT/(transformers.__version__+'.json')
    file.write_bytes((json.dumps(report, indent=2)+'\n').encode())
    print(versions, [t['max_diffs'] for t in comparisons], len(tests))


if __name__ == '__main__':
    main()
