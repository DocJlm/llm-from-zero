"""Split Lab21's packed next-token examples and count targets versus context positions."""
import argparse
import json
from pathlib import Path

from language_objectives import IGNORE, packed_batch


def split_batch(batch, width, lookback=0, keep_tail=False):
    if type(width) is not int or width<1 or type(lookback) is not int or lookback<0:
        raise ValueError("width must be positive and lookback nonnegative")
    inputs=batch["x"].tolist()
    labels=batch["y"].tolist()
    owners=batch["input_doc_ids"].tolist()
    full, tail=divmod(len(labels),width)
    end=len(labels) if keep_tail else full*width
    blocks=[]
    for start in range(0,end,width):
        stop=min(start+width,end)
        context_start=max(0,start-lookback)
        scored=[]
        for pos in range(start,stop):
            if labels[pos]==IGNORE:
                continue
            full_context=[j for j in range(pos+1) if owners[j]==owners[pos]]
            visible=[j for j in full_context if j>=context_start]
            scored.append(dict(input_position=pos,target_position=pos+1,target=labels[pos],
                               visible=visible,missing_same_document=len(full_context)-len(visible)))
        blocks.append(dict(start=start,stop=stop,context_start=context_start,
                           input_ids=inputs[context_start:stop],new_labels=labels[start:stop],scored=scored))
    return dict(stream_length=len(labels)+1,shifted_positions=len(labels),width=width,lookback=lookback,
                keep_tail=keep_tail,full_blocks=full,tail_positions=tail,blocks=blocks,
                counted_targets=sum(len(b["scored"]) for b in blocks),
                incomplete_context_targets=sum(r["missing_same_document"]>0 for b in blocks for r in b["scored"]))


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--width",type=int,default=4,help="maximum new shifted positions per block")
    parser.add_argument("--lookback",type=int,default=0,help="extra earlier input positions per block")
    parser.add_argument("--keep-tail",action="store_true",help="also score the final partial block")
    args=parser.parse_args()
    records=json.loads(Path(__file__).with_name("corpus.json").read_bytes())
    print(json.dumps(split_batch(packed_batch(records),args.width,args.lookback,args.keep_tail),indent=2))
