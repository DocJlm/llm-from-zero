"""CPU calculations for embeddings, shifted language targets and masked loss."""

import argparse
import hashlib
import json
from pathlib import Path
import platform
import sys

import numpy as np
import torch
from torch import nn
from torch.nn import functional as F

HERE = Path(__file__).resolve().parent
LAB20 = HERE.parent / "20-text-tokenization"
sys.path.insert(0, str(LAB20))
from text_tokenization import ByteBPE

PAD, BOS, EOS, IGNORE = 259, 260, 256, -100
VOCAB, CHANNELS, LR = 261, 3, 0.1
DTYPE = torch.float64


def configure():
    torch.set_num_threads(1)
    torch.manual_seed(42)


def tokenizer():
    config = json.loads((HERE / "tokenizer.json").read_text(encoding="utf-8"))
    if config["merges"] != [[65, 73], [257, 32]]:
        raise ValueError("this experiment reserves IDs for the fixed two-merge tokenizer")
    return ByteBPE.from_dict(config)


def documents(records, codec=None):
    if codec is None:
        codec = tokenizer()
    if not isinstance(records, list) or not records:
        raise ValueError("provide at least one document")
    seen, result = set(), []
    for row in records:
        if not isinstance(row, dict) or set(row) != {"id", "text"}:
            raise ValueError("documents need exactly id and text")
        if not isinstance(row["id"], str) or not row["id"] or row["id"] in seen:
            raise ValueError("document IDs must be unique nonempty strings")
        seen.add(row["id"])
        result.append([BOS] + codec.encode(row["text"]) + [EOS])
    return result


def padded_batch(records, codec=None):
    docs = documents(records, codec)
    length = max(len(doc)-1 for doc in docs)
    x = torch.full((len(docs), length), PAD, dtype=torch.long)
    y = torch.full_like(x, IGNORE)
    lengths = []
    for i, doc in enumerate(docs):
        n = len(doc)-1
        x[i, :n] = torch.tensor(doc[:-1], dtype=torch.long)
        y[i, :n] = torch.tensor(doc[1:], dtype=torch.long)
        lengths.append(n)
    return {"documents": docs, "x": x, "y": y, "lengths": lengths,
            "input_valid": x != PAD, "loss_valid": y != IGNORE}


def packed_batch(records, codec=None):
    docs = documents(records, codec)
    tokens, doc_ids = [], []
    for index, doc in enumerate(docs):
        tokens.extend(doc)
        doc_ids.extend([index]*len(doc))
    x = torch.tensor(tokens[:-1], dtype=torch.long)
    y = torch.tensor(tokens[1:], dtype=torch.long)
    left_doc = torch.tensor(doc_ids[:-1], dtype=torch.long)
    right_doc = torch.tensor(doc_ids[1:], dtype=torch.long)
    y[left_doc != right_doc] = IGNORE
    pos = torch.arange(len(x))
    # This is our explicit convention: True means "may use". No attention API is invoked.
    allowed = (pos[None, :] <= pos[:, None]) & (left_doc[:, None] == left_doc[None, :])
    return {"documents": docs, "x": x, "y": y, "input_doc_ids": left_doc,
            "loss_valid": y != IGNORE, "allowed_context": allowed}


def masked_ce(logits, labels):
    if logits.ndim != 3 or labels.shape != logits.shape[:2]:
        raise ValueError("expected logits (B,T,V), labels (B,T)")
    if labels.dtype != torch.long or not logits.is_floating_point():
        raise ValueError("labels must be long and logits must be floating point")
    if logits.device != labels.device or not torch.isfinite(logits).all():
        raise ValueError("same device and finite logits are required")
    valid = labels != IGNORE
    count = int(valid.sum())
    if count == 0:
        raise ValueError("no supervised positions; do not divide by zero or take a training step")
    if ((labels[valid] < 0) | (labels[valid] >= logits.shape[-1])).any():
        raise ValueError("non-ignored target outside vocabulary")
    each = F.cross_entropy(logits.reshape(-1, logits.shape[-1]), labels.reshape(-1),
                           ignore_index=IGNORE, reduction="none").reshape_as(labels)
    return each.sum()/count, each, count


def embedding_probe():
    weights = torch.tensor([[0.,0.],[1.,2.],[-1.,1.],[2.,0.]], dtype=DTYPE)
    ids = torch.tensor([[1,2,1],[3,0,2]], dtype=torch.long)
    embedding = nn.Embedding(4,2,dtype=DTYPE)
    with torch.no_grad():
        embedding.weight.copy_(weights)
    actual = embedding(ids)
    separate = weights.clone().requires_grad_()
    via_onehot = F.one_hot(ids, num_classes=4).to(DTYPE) @ separate
    actual.sum().backward()
    via_onehot.sum().backward()
    return {"weight": weights.tolist(), "ids": ids.tolist(), "lookup": actual.detach().tolist(),
            "onehot_product": via_onehot.detach().tolist(),
            "lookup_gradient": embedding.weight.grad.tolist(), "onehot_gradient": separate.grad.tolist()}


def padding_and_tying_probe():
    weight = torch.tensor([[0.,0.],[1.,2.],[-1.,1.],[2.,0.]], dtype=DTYPE)
    embedding = nn.Embedding(4,2,padding_idx=0,dtype=DTYPE)
    with torch.no_grad():
        embedding.weight.copy_(weight)
    embedding(torch.tensor([0,1],dtype=torch.long)).sum().backward()
    lookup_only = embedding.weight.grad.clone()
    embedding.zero_grad(set_to_none=True)
    hidden = embedding(torch.tensor([1],dtype=torch.long))
    tied_logits = F.linear(hidden, embedding.weight)
    loss = F.cross_entropy(tied_logits, torch.tensor([2],dtype=torch.long))
    loss.backward()
    shared_gradient = embedding.weight.grad.clone()
    probability = tied_logits.detach().softmax(-1)
    with torch.no_grad():
        embedding.weight[0].copy_(torch.tensor([9.,9.],dtype=DTYPE))
    return {"weight_before": weight.tolist(), "lookup_only_gradient": lookup_only.tolist(),
            "tied_logits": tied_logits.detach().tolist(), "tied_probability": probability.tolist(),
            "tied_target": 2, "tied_loss": loss.item(), "tied_gradient": shared_gradient.tolist(),
            "manually_changed_padding_output": embedding(torch.tensor([0])).detach().tolist()}


def loss_probe():
    logits = torch.log(torch.tensor([[[2.,1.,1.],[1.,2.,1.],[1.,1.,2.]]],dtype=DTYPE)).requires_grad_()
    labels = torch.tensor([[0,1,IGNORE]],dtype=torch.long)
    loss, each, count = masked_ce(logits, labels)
    loss.backward()
    # An ignored score position can still supply context to a later supervised position.
    e = torch.tensor([[1.],[2.]],dtype=DTYPE,requires_grad=True)
    hidden = torch.stack([e[0],e[0]+e[1]])
    contextual_logits = torch.cat([hidden,-hidden],dim=-1).unsqueeze(0)
    contextual_logits.retain_grad()
    contextual_loss, _, _ = masked_ce(contextual_logits,torch.tensor([[IGNORE,0]],dtype=torch.long))
    contextual_loss.backward()
    return {"logits": logits.detach().tolist(),"labels":labels.tolist(),"count":count,
            "each":each.detach().tolist(),"loss":loss.item(),"gradient":logits.grad.tolist(),
            "ignored_context_example":{"input_values":e.detach().tolist(),
                "logits":contextual_logits.detach().tolist(),"labels":[[IGNORE,0]],
                "logits_gradient":contextual_logits.grad.tolist(),"input_gradient":e.grad.tolist(),
                "loss":contextual_loss.item()}}


class TokenBigram(nn.Module):
    """Only the current token affects its next-token scores; no full context model."""
    def __init__(self):
        super().__init__()
        self.embedding = nn.Embedding(VOCAB, CHANNELS, padding_idx=PAD, dtype=DTYPE)
        self.head = nn.Linear(CHANNELS,VOCAB,bias=False,dtype=DTYPE)
        with torch.no_grad():
            a = torch.arange(VOCAB*CHANNELS,dtype=DTYPE).reshape(VOCAB,CHANNELS)
            self.embedding.weight.copy_((a.remainder(11)-5)/10)
            self.embedding.weight[PAD].zero_()
            self.head.weight.copy_((a.remainder(7)-3)/10)

    def forward(self, ids):
        return self.head(self.embedding(ids))


def values(model):
    return {name: p.detach().tolist() for name,p in model.named_parameters()}


def one_step(records):
    batch = padded_batch(records)
    model = TokenBigram()
    optimizer = torch.optim.SGD(model.parameters(),lr=LR,foreach=False)
    before = values(model)
    logits = model(batch["x"])
    logits.retain_grad()
    loss, each, count = masked_ce(logits,batch["y"])
    optimizer.zero_grad(set_to_none=True)
    loss.backward()
    gradients = {name:p.grad.tolist() for name,p in model.named_parameters()}
    score_gradient = logits.grad.tolist()
    optimizer.step()
    with torch.no_grad():
        after_logits = model(batch["x"])
        after_loss, _, _ = masked_ce(after_logits,batch["y"])
    return {"x":batch["x"].tolist(),"labels":batch["y"].tolist(),"count":count,
            "before":before,"logits_before":logits.detach().tolist(),"per_position_loss":each.detach().tolist(),
            "loss_before":loss.item(),"parameter_gradients":gradients,"logit_gradients":score_gradient,
            "lr":LR,"after":values(model),"loss_after":after_loss.item(),
            "logits_after":after_logits.tolist(),"parameter_count":sum(p.numel() for p in model.parameters()),
            "scope":"one actual SGD update of a current-token-only model; no performance or generalization claim"}


def json_batch(batch):
    return {key:value.tolist() if isinstance(value,torch.Tensor) else value for key,value in batch.items()}


def run():
    configure()
    records=json.loads((HERE/"corpus.json").read_text(encoding="utf-8"))
    return {"metadata":{"python":platform.python_version(),"torch":str(torch.__version__),"numpy":np.__version__,
                        "dtype":"float64","device":"cpu","threads":torch.get_num_threads(),
                        "script_sha256":hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                        "lab20_code_sha256":hashlib.sha256((LAB20/"text_tokenization.py").read_bytes()).hexdigest(),
                        "tokenizer_sha256":hashlib.sha256((HERE/"tokenizer.json").read_bytes()).hexdigest(),
                        "corpus_sha256":hashlib.sha256((HERE/"corpus.json").read_bytes()).hexdigest()},
            "config":{"pad":PAD,"bos":BOS,"eos":EOS,"ignore":IGNORE,"vocab":VOCAB,
                      "channels":CHANNELS,"lr":LR,"class_weights":None,"label_smoothing":0.0,
                      "seed":42,"embedding_initialization":"(arange(V*C)%11-5)/10; PAD row zero",
                      "head_initialization":"(arange(V*C)%7-3)/10; no bias; untied"},
            "records":records,"tokenizer":tokenizer().to_dict(),"embedding":embedding_probe(),
            "padding_tying":padding_and_tying_probe(),"masked_loss":loss_probe(),
            "padded":json_batch(padded_batch(records)),"packed_first_two":json_batch(packed_batch(records[:2])),
            "one_step":one_step(records)}


def save_output(directory,report):
    directory.mkdir(parents=True,exist_ok=False)
    with (directory/"report.json").open("x",encoding="utf-8") as handle:
        json.dump(report,handle,ensure_ascii=False,indent=2,allow_nan=False)
        handle.write("\n")


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",type=Path,help="new directory; default writes no files")
    args=parser.parse_args()
    if args.output is not None and args.output.exists():
        parser.error("output already exists; choose a new directory")
    report=run()
    if args.output is not None:
        save_output(args.output,report)
    print(json.dumps({"lookup_shape":[2,3,2],"batch_shape":list(np.shape(report["padded"]["x"])),
                      "valid_positions":report["one_step"]["count"],
                      "loss_before":report["one_step"]["loss_before"],"loss_after":report["one_step"]["loss_after"],
                      "packed_targets":report["packed_first_two"]["y"]},ensure_ascii=False))


if __name__=="__main__":
    main()
