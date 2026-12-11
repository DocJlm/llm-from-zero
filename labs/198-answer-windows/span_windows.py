"""Inspect window coverage and ordered extractive-answer endpoints using only the standard library."""
import argparse
import json


def windows(length, width, stride):
    if length < 1 or width < 1 or not 1 <= stride <= width:
        raise ValueError("length and width must be positive; stride must be between 1 and width")
    return [(start, min(start+width, length)) for start in range(0, length, stride)]


def inspect(length, width, stride, start, stop):
    if not 0 <= start < stop <= length:
        raise ValueError("the answer must be a nonempty half-open interval inside the paragraph")
    slices = windows(length, width, stride)
    whole = [(a,b) for a,b in slices if a <= start and stop <= b]
    last_start = start // stride * stride
    return dict(length=length, width=width, stride=stride, answer=[start,stop],
                windows=slices, containing=whole, latest_possible_start=last_start,
                guaranteed_span_length=width-stride+1)


def ranked_pairs(starts, ends, passage_positions, max_length):
    """Return legal spans by descending score; break ties by earlier start, then earlier end."""
    if len(starts)!=len(ends) or max_length<1:
        raise ValueError("incompatible scores or length bound")
    positions = list(passage_positions)
    if not positions or positions != list(range(positions[0],positions[-1]+1)) or not 0<=positions[0]<=positions[-1]<len(starts):
        raise ValueError("expected one contiguous run of passage positions")
    candidates = []
    for i in positions:
        for j in range(i,min(positions[-1]+1,i+max_length)):
            candidates.append((starts[i]+ends[j], i, j))
    return sorted(candidates, key=lambda x:(-x[0],x[1],x[2]))


def demo():
    labels = ["[CLS]","码","是","什","么","[SEP]","蓝","舟","到","站","[SEP]","[PAD]"]
    starts = [-9]*6+[5,0,6,0]+[-9,-9]
    ends = [-9]*6+[0,8,0,1]+[-9,-9]
    independent = [starts.index(max(starts)), ends.index(max(ends))]
    best = ranked_pairs(starts,ends,range(6,10),3)[0]
    return dict(tokens=labels, starts=starts, ends=ends, independent_inclusive=independent,
                best_legal_inclusive=[best[1],best[2]], score=best[0], answer="".join(labels[best[1]:best[2]+1]))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--length",type=int,default=10)
    parser.add_argument("--width",type=int,default=7)
    parser.add_argument("--stride",type=int,default=7)
    parser.add_argument("--start",type=int,default=6)
    parser.add_argument("--stop",type=int,default=8)
    args=parser.parse_args()
    print(json.dumps({"coverage":inspect(**vars(args)), "endpoint_demo":demo()},ensure_ascii=False,indent=2))


if __name__=="__main__":
    main()
