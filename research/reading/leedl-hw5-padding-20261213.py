"""Probe the two pinned HW05 implementations on CPU. No Fairseq installation or training."""
from hashlib import sha256
from importlib import import_module
import json
from math import atanh, tanh
from pathlib import Path
import sys
from types import SimpleNamespace

import torch
from torch import nn
from torch.nn import functional as F
from torch.nn.utils.rnn import pack_padded_sequence, pad_packed_sequence

source = import_module("leedl-hw5-split-20261213")
HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "manifests/leedl-hw5-padding-20261213.json"


class Base(nn.Module):
    """Only stand in for dictionary registration and the no-cache setter."""
    def __init__(self, dictionary):
        super().__init__()
        self.dictionary = dictionary

    def set_incremental_state(self, state, key, value):
        assert state is None and key == "cached_state"


def make(cells, indices, bias):
    scope = dict(FairseqEncoder=Base, FairseqIncrementalDecoder=Base, torch=torch, nn=nn, F=F)
    for i in indices:
        exec(source.text(cells[i]), scope)
    opts = SimpleNamespace(encoder_embed_dim=1, encoder_ffn_embed_dim=1, encoder_layers=1,
                           decoder_embed_dim=2, decoder_ffn_embed_dim=2, decoder_layers=1,
                           dropout=0., share_decoder_input_output_embed=True)
    dictionary = SimpleNamespace(pad=lambda: 0)
    enc = scope["RNNEncoder"](opts, dictionary, nn.Embedding(3,1,padding_idx=0)).double().eval()
    dec = scope["RNNDecoder"](opts, dictionary, nn.Embedding(3,2,padding_idx=0)).double().eval()
    for block in (enc, dec):
        for p in block.parameters():
            p.zero_()
    for suffix in ("", "_reverse"):
        getattr(enc.rnn, "weight_ih_l0" + suffix)[2,0] = 1
        getattr(enc.rnn, "bias_ih_l0" + suffix)[2] = bias
    # Candidate values for token IDs 1 and 2 stay at +1/2 and -1/2 in both controls.
    enc.embed_tokens.weight[1,0] = atanh(.5) - bias
    enc.embed_tokens.weight[2,0] = atanh(-.5) - bias
    # The decoder query is zero. Nonpadding scores tie. Read out two logits.
    dec.embed_tokens.weight[1:].copy_(torch.eye(2))
    assert dec.output_projection.weight is dec.embed_tokens.weight
    dec.attention.output_proj.weight[:,:2].copy_(torch.eye(2))
    dec.rnn.weight_ih_l0[4:].copy_(torch.eye(2))
    return enc, dec


def manual(ids, pad):
    def step(seq):
        h, values = 0., []
        for i in seq:
            h = (h + [pad, .5, -.5][i]) / 2
            values.append(h)
        return values
    fw, bw = step(ids), step(ids[::-1])[::-1]
    visible = [[a,b] for i,a,b in zip(ids,fw,bw,strict=True) if i]
    state = [fw[-1],bw[0]]
    context = [sum(x)/len(x) for x in zip(*visible)]
    logits = [0.] + [(tanh(tanh(x))+s)/2 for x,s in zip(context,state)]
    return [visible, state, logits]


def compact(enc, src):
    # Construct a right-padded batch in original order, then restore positions as well as row order.
    keep = src.ne(0)
    seqs = [s[m] for s,m in zip(src,keep)]
    aligned = nn.utils.rnn.pad_sequence(seqs,batch_first=True)
    lengths = keep.sum(1)
    packed = pack_padded_sequence(enc.embed_tokens(aligned), lengths, batch_first=True, enforce_sorted=False)
    encoded, state = enc.rnn(packed)
    x, got = pad_packed_sequence(encoded,batch_first=True)
    assert torch.equal(got, lengths)
    restored = x.new_zeros(*src.shape,2)
    for i,n in enumerate(got):
        restored[i,keep[i]] = x[i,:n]
    return restored.transpose(0,1), enc.combine_bidir(state,src.size(0)), (~keep).t()


def observe(dec, encoded):
    states, last, mask = encoded
    start = torch.ones((last.size(1),1), dtype=torch.long)
    _, scores = dec.attention(dec.embed_tokens(start).transpose(0,1),states,mask)
    logits, _ = dec(start, encoded)
    assert torch.equal(scores[:,0][mask.t()],torch.zeros_like(scores[:,0][mask.t()]))
    assert torch.allclose(scores[:,0].sum(1),torch.ones(last.size(1),dtype=torch.float64))
    return logits[:,0], scores[:,0]


def check(actual, expected):
    for x,y in zip(actual,expected,strict=True):
        torch.testing.assert_close(x,x.new_tensor(y),atol=1e-13,rtol=0)


def inspect(enc, dec, pad):
    short = torch.tensor([[1,2]])
    clean = enc(short)
    ref = observe(dec,clean)[0][0]
    check([clean[0][:,0],clean[1][0,0],ref],manual([1,2],pad))
    cases = []
    for count in [1,2,4]:
        for left in [True,False]:
            ids = [0]*count+[1,2] if left else [1,2]+[0]*count
            companion = [1,2]+[1]*count
            src = torch.tensor([ids,companion])
            lengths = src.ne(0).sum(1)
            batch = enc(src,src_lengths=lengths)
            assert all(torch.equal(a,b) for a,b in zip(batch,enc(src)))
            states,last,mask = batch
            actual, attn = observe(dec,batch)
            valid = ~mask[:,0]
            check([states[valid,0],last[0,0],actual[0]],manual(ids,pad))
            assert attn[0,valid].tolist() == [.5,.5]
            # Evaluate the two decoder paths separately with the same unpadded reference.
            corrected = compact(enc,src)
            packed, _ = observe(dec,corrected)
            assert torch.equal(mask,corrected[2])
            for row,seq in enumerate(([1,2],companion)):
                alone = enc(torch.tensor([seq]))
                check([corrected[0][~mask[:,row],row],corrected[1][:,row],packed[row]],
                      [alone[0][:,0].tolist(),alone[1][:,0].tolist(),observe(dec,alone)[0][0].tolist()])
            via_states = observe(dec,(states,corrected[1],mask))[0][0]
            via_last = observe(dec,(corrected[0],last,mask))[0][0]
            if pad:
                assert (via_states-ref).abs().max().item() > 1e-5
            else:
                torch.testing.assert_close(via_states,ref,atol=1e-13,rtol=0)
            assert (via_last-ref).abs().max().item() > 1e-5
            torch.testing.assert_close(via_states+via_last-ref,actual[0],atol=1e-13,rtol=0)
            change = (states[valid,0]-clean[0][:,0]).abs().amax(0)
            assert change[1 if left else 0] < 1e-13
            assert (change[0 if left else 1] > 1e-5).item() == bool(pad)
            cases.append(dict(side="left" if left else "right",padding=count,attention=attn[0].tolist(),
                              hidden=states[valid,0].tolist(),final=last[0,0].tolist(),logits=actual[0].tolist(),
                              attention_only_delta=(via_states-ref).tolist(),initial_only_delta=(via_last-ref).tolist(),
                              packed_max_diff=float((packed[0]-ref).abs().max())))
    return dict(pad_candidate=pad, reference=manual([1,2],pad), cases=cases)


@torch.no_grad()
def main():
    torch.set_num_threads(1)
    torch.manual_seed(73)
    local, course = source.versions()
    variants = {"local":[43,45,47],"course":[46,49,52]}
    outputs, sources = [], []
    for (name, indices), cells in zip(variants.items(), (local,course), strict=True):
        sources.append(dict(name=name, cells={str(i):sha256(source.text(cells[i]).encode()).hexdigest()
                                             for i in indices}))
        outputs.append([inspect(*make(cells,indices,atanh(pad)),pad) for pad in [.25,0.]])
    assert outputs[0] == outputs[1]
    return dict(sources=sources, torch=torch.__version__, python=sys.version.split()[0], device="cpu",
                driver=sha256(Path(__file__).read_bytes()).hexdigest(), identical=True, runs=outputs[0])


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    result = main()
    if sys.argv[1:] == ["--write"]:
        OUT.write_bytes((json.dumps(result,indent=2)+"\n").encode())
    elif not sys.argv[1:]:
        assert result == json.loads(OUT.read_bytes())
    else:
        raise SystemExit("use --write to save a local receipt or no arguments to replay")
    for run in result["runs"]:
        print(run["pad_candidate"],run["reference"],run["cases"][2])
