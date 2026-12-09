"""Offline exercise on original answers and frozen extraction outputs. No API or model."""
from collections import defaultdict
import json
from pathlib import Path
import re
from statistics import mean


def metrics(groups):
    if not groups or any(not group for group in groups):
        raise ValueError("need nonempty groups")
    if any(type(x) is not int or x not in (0,1) for group in groups for x in group):
        raise ValueError("scores must be binary integers")
    return dict(per_attempt=mean(x for group in groups for x in group),
                per_question=mean(mean(group) for group in groups),
                any_hit=mean(int(any(group)) for group in groups))


def review():
    data = json.loads(Path(__file__).with_name("extracted-examples.json").read_bytes())
    old, strict = defaultdict(list), defaultdict(list)
    for row in data["rows"]:
        q = row["question"]
        if len(old[q])+1 != row["attempt"]:
            raise ValueError("incorrect attempt order")
        try:
            parsed = int(row["extracted"])
        except ValueError:
            parsed = None
        hit = int(parsed == row["target"])
        if parsed != row["parsed"] or hit != row["score"]:
            raise ValueError("saved extraction or score does not match")
        old[q].append(hit)
        # A different classroom contract: one box, digits only, no additional text.
        match = re.fullmatch(r"\\boxed\{([0-9]+)\}",row["text"])
        strict[q].append(int(match is not None and int(match[1])==row["target"]))
    if dict(old) != {"R":[1,1,1,1],"S":[0,0,0,0]} or sum(map(sum,strict.values())) != 1:
        raise ValueError("expected both complete example groups")
    return dict(saved_extractor=metrics(list(old.values())),single_box=metrics(list(strict.values())),
                second_trace=metrics(data["binary_examples"]),unequal_attempts=metrics([[1],[0,0,0]]))


if __name__=="__main__":
    print(json.dumps(review(),indent=2))
