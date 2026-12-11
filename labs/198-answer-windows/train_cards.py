"""Train one predeclared bidirectional span encoder on the original dispatch cards."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import platform
import time

import torch
from torch import nn
from torch.nn import functional as F

from cards import (DOC_START, DOC_STOP, HERE, KEYS, PLAN, SEQ_LEN, VOCAB, heldout_items,
                   identity, make_cards, training_item, training_order)
from span_windows import ranked_pairs


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def write_json(path, value):
    path.write_bytes((json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False)+"\n").encode())


class CardEncoder(nn.Module):
    def __init__(self):
        super().__init__()
        h = PLAN["width"]
        self.tokens = nn.Embedding(VOCAB,h)
        self.positions = nn.Embedding(SEQ_LEN,h)
        self.segments = nn.Embedding(2,h)
        self.norm = nn.LayerNorm(h)
        self.layers = nn.ModuleList(nn.TransformerEncoderLayer(h, PLAN["heads"], PLAN["ffn"],
                                    dropout=PLAN["dropout"], activation="gelu", batch_first=True)
                                    for _ in range(PLAN["layers"]))
        self.endpoints = nn.Linear(h,2)

    def forward(self, ids):
        positions = torch.arange(ids.shape[1],device=ids.device)
        segments = (positions >= DOC_START).long()
        states = self.norm(self.tokens(ids) + self.positions(positions) + self.segments(segments))
        for layer in self.layers:
            states = layer(states)
        return self.endpoints(states).unbind(dim=-1)


def configure(seed):
    torch.manual_seed(seed)
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)


def evaluate(model, cards, mode, output):
    model.eval()
    items = list(heldout_items(cards,mode))
    right_per_card = Counter()
    per_row = Counter()
    counts = Counter()
    predicted_pairs = [set() for _ in cards]
    legal = range(DOC_START,DOC_STOP)
    with torch.inference_mode(), output.open("xb") as stream:
        for start in range(0,len(items),25):
            batch = items[start:start+25]
            ids = torch.tensor([item[3][0] for item in batch])
            left, right = model(ids)
            for meta, scores_a, scores_b in zip(batch,left.tolist(),right.tolist(),strict=True):
                card_id, variant, key, (_,a,b,row) = meta
                _,i,j = ranked_pairs(scores_a,scores_b,legal,PLAN["max_answer_tokens"])[0]
                first = scores_a.index(max(scores_a))
                last = scores_b.index(max(scores_b))
                correct = (i,j) == (a,b)
                counts["exact"] += correct
                counts["independent_exact"] += (first,last)==(a,b)
                counts["independent_illegal"] += not (DOC_START<=first<=last<DOC_STOP and last-first+1<=PLAN["max_answer_tokens"])
                counts["predict_middle_code"] += (i,j)==(DOC_START+7,DOC_START+8)
                counts["middle_baseline_exact"] += row==PLAN["center_zero_based_row"]
                per_row[row] += correct
                right_per_card[card_id] += correct
                predicted_pairs[card_id].add((i,j))
                record=dict(card=card_id,variant=variant,query_key=key,target=[a,b],target_row=row,
                            start_scores=scores_a,end_scores=scores_b,independent=[first,last],selected=[i,j])
                stream.write((json.dumps(record,separators=(",",":"),allow_nan=False)+"\n").encode())
    return dict(requests=len(items),**counts,correct_by_row=[per_row[r] for r in range(KEYS)],
                requests_by_row=[sum(item[3][3]==r for item in items) for r in range(KEYS)],
                cards_all_five_correct=sum(right_per_card[k]==KEYS for k in range(len(cards))),
                cards_with_five_distinct_predictions=sum(len(v)==KEYS for v in predicted_pairs))


def train(seed, layout, output):
    output.mkdir(parents=True,exist_ok=False)
    configure(seed)
    train_set, test_set = make_cards()
    model = CardEncoder()
    # Hash tensor values rather than container headers, which can depend on the filename.
    initial = sha256(b"".join(t.detach().contiguous().numpy().tobytes() for t in model.state_dict().values())).hexdigest()
    optimizer = torch.optim.AdamW(model.parameters(),lr=PLAN["lr"],weight_decay=PLAN["weight_decay"])
    begin = time.monotonic()
    history = []
    row_counts = Counter()
    for epoch in range(PLAN["epochs"]):
        order = training_order(len(train_set),epoch)
        for start in range(0,len(order),PLAN["batch_size"]):
            indices=order[start:start+PLAN["batch_size"]]
            batch=[training_item(train_set,k,layout,epoch) for k in indices]
            ids,a,b,rows = zip(*batch)
            row_counts.update(rows)
            left,right = model(torch.tensor(ids))
            loss=(F.cross_entropy(left,torch.tensor(a))+F.cross_entropy(right,torch.tensor(b)))/2
            optimizer.zero_grad(set_to_none=True)
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(),PLAN["max_grad_norm"],error_if_nonfinite=True)
            optimizer.step()
            history.append(dict(update=len(history)+1,epoch=epoch+1,loss=float(loss.detach()),card_ids=indices))
    train_seconds = time.monotonic()-begin
    write_json(output/"updates.json",history)
    torch.save(model.state_dict(),output/"final.pt")
    evaluations = {mode:evaluate(model,test_set,mode,output/(mode+".jsonl")) for mode in ("move_record","change_query")}
    info=dict(seed=seed,layout=layout,updates=len(history),parameters=sum(p.numel() for p in model.parameters()),
              train_seconds=train_seconds,python=platform.python_version(),torch=torch.__version__,device="cpu",
              train_cards_sha256=identity(train_set),test_cards_sha256=identity(test_set),initial_tensor_sha256=initial,
              train_shown_by_row=[row_counts[r] for r in range(KEYS)],evaluations=evaluations,
              sources={name:digest(HERE/name) for name in ["plan.json","cards.py","train_cards.py","span_windows.py"]},
              files={f.name:digest(f) for f in sorted(output.iterdir())})
    write_json(output/"run.json",info)
    print(seed,layout,len(history),{k:v["exact"] for k,v in evaluations.items()},flush=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed",required=True,type=int,choices=PLAN["seeds"])
    parser.add_argument("--layout",required=True,choices=PLAN["layouts"])
    parser.add_argument("--out",required=True,type=Path)
    args=parser.parse_args()
    train(args.seed,args.layout,args.out)
