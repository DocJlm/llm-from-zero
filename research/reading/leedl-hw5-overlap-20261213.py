"""Attribute changes in validation overlap while keeping the IDs and train split fixed."""
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
from random import Random
import sys

ROOT = Path(__file__).resolve().parents[2]
LAB = ROOT / "labs/34-data-pipeline/parallel"
sys.path.insert(0, str(LAB))
import pairs

STEPLIST = ("strip", "halfwidth", "remove_parentheses", "remove_spaces", "remove_dash",
            "replace_curly_quotes", "remove_underscore", "surround_punctuation", "collapse_spaces")


def stages(en, zh):
    en, zh = en.strip(), zh.strip()
    yield en, zh
    zh = zh.translate(pairs.HALF)
    yield en, zh
    en, zh = pairs.PARENS.sub("", en), pairs.PARENS.sub("", zh)
    yield en, zh
    zh = zh.replace(" ", "")
    yield en, zh
    en, zh = en.replace("-", ""), zh.replace("—", "")
    yield en, zh
    zh = zh.replace("“", '"').replace("”", '"')
    yield en, zh
    zh = zh.replace("_", "")
    yield en, zh
    en, zh = en.translate(pairs.EN), zh.translate(pairs.ZH)
    yield en, zh
    yield " ".join(en.split()), " ".join(zh.split())


def measure(path):
    data = pairs.read_members(path, "corpus", ["raw.en", "raw.zh"])
    # Keep original line numbers throughout. The final text determines eligibility even at step zero.
    raw = list(zip(data["raw.en"], data["raw.zh"], strict=True))
    del data
    retained = []
    for i, (x, y) in enumerate(raw):
        a, b = len(pairs.clean_english(x).split()), len(pairs.clean_chinese(y))
        if min(a, b) >= 1 and max(a, b) <= min(1000, 9*min(a, b)):
            retained.append(i)
    ranks = list(range(len(retained)))
    Random(73).shuffle(ranks)
    flags = bytes(v / len(retained) >= .99 for v in ranks)
    split = sha256(flags).hexdigest()
    prev = json.loads((LAB / "results.json").read_bytes())["corpus"]
    assert split == prev["membership_sha256"]
    def final(i):
        x, y = raw[i]
        return pairs.clean_english(x), pairs.clean_chinese(y)
    valid = {i:final(i) for i,flag in zip(retained,flags) if flag}
    assert len(valid) == prev["valid"]
    wanted = set(valid.values())
    en_keys, zh_keys = map(set, zip(*wanted))
    seen_en, seen_zh = set(), set()
    train = defaultdict(list)
    for i,flag in zip(retained,flags):
        if flag:
            continue
        x, y = final(i)
        if x in en_keys:
            seen_en.add(x)
        if y in zh_keys:
            seen_zh.add(y)
        if (x,y) in wanted:
            train[x,y].append(i)
    tags = Counter()
    for i,(x,y) in valid.items():
        if (x,y) in train:
            tags["same_pair"] += 1
        elif x in seen_en and y in seen_zh:
            tags["separate_only"] += 1
        elif x in seen_en:
            tags["only_english"] += 1
        elif y in seen_zh:
            tags["only_chinese"] += 1
        else:
            tags["neither"] += 1
    # Every later step is a function of the current pair. Once two pairs coincide,
    # they cannot diverge. Only final matches can contribute at any earlier step.
    vectors = {}
    for pair, others in train.items():
        for i in others + [j for j in valid if valid[j] == pair]:
            vectors[i] = list(stages(*raw[i]))
            assert vectors[i][-1] == pair and len(vectors[i]) == len(STEPLIST)
    rows, additions, prior, changes = [], [], set(), []
    for k, name in enumerate(STEPLIST):
        matching = {i for i,key in valid.items() if key in train and
                    any(vectors[i][k] == vectors[j][k] for j in train[key])}
        assert prior <= matching
        for i in sorted(matching - prior) if k else []:
            origin = [j for j in train[valid[i]] if vectors[i][k] == vectors[j][k]]
            sides = [["en","zh"][n] for n in range(2)
                     if any(vectors[i][k-1][n] != vectors[j][k-1][n] for j in origin)]
            diffs = []
            for j in origin:
                before = vectors[i][k-1][1]
                relative = vectors[j][k-1][1]
                offsets = [[m, f"U+{ord(a):04X}", f"U+{ord(b):04X}"]
                           for m,(a,b) in enumerate(zip(before, relative, strict=True), 1) if a != b]
                diffs.append(dict(train_line=j+1, zh_changes=offsets))
            additions.append(dict(step=name, differing_before=sides, valid_line=i+1, compared=diffs))
        hit_pairs = {vectors[i][k] for i in matching}
        if k:
            bridge = defaultdict(dict)
            for i in sorted(prior):
                bridge[vectors[i][k]].setdefault(vectors[i][k-1], i)
            merged = []
            for group in bridge.values():
                if len(group) > 1:
                    sides = [["en","zh"][n] for n in range(2) if len({pair[n] for pair in group}) > 1]
                    merged.append(dict(valid_examples=[i+1 for i in group.values()], differing_before=sides))
            new_keys = len(hit_pairs - bridge.keys())
            assert len(hit_pairs) == rows[-1]["keys"] + new_keys - sum(len(g)-1 for g in bridge.values())
            if merged or new_keys:
                changes.append(dict(step=name, merges=merged, new_keys=new_keys))
        rows.append(dict(step=name, rows=len(matching), keys=len(hit_pairs)))
        prior = matching
    assert tags["same_pair"] == rows[-1]["rows"] == prev["pair"]["rows"]
    assert rows[-1]["keys"] == prev["pair"]["keys"]
    start = {vectors[i][0] for i in prior if vectors[i][0] in
             {vectors[j][0] for j in train[valid[i]]}}
    mapped = {(pairs.clean_english(x), pairs.clean_chinese(y)) for x,y in start}
    assert len(start) == rows[0]["keys"] and mapped <= set(train)
    assert sum(tags.values()) == len(valid)
    assert tags["same_pair"] + tags["separate_only"] + tags["only_english"] == prev["source"]["rows"]
    assert tags["same_pair"] + tags["separate_only"] + tags["only_chinese"] == prev["target"]["rows"]
    return dict(split=split, original_lines=len(raw), valid=len(valid), categories=dict(tags),
                steps=rows, added=additions, candidates=len(vectors), from_raw_hits=len(mapped),
                new_final_keys=len(set(train)-mapped), transitions=changes)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    folder = ROOT / ".references/leedl-translation-20261213"
    a, b = [folder / f"{name}-ted2020.tgz" for name in ["Vento1997", "brantjao"]]
    result = measure(a)
    assert result == measure(b)
    result.update(inputs=[a.name, b.name], sha256=pairs.FILES["corpus"],
                  driver=sha256(Path(__file__).read_bytes()).hexdigest(),
                  helper=sha256(Path(pairs.__file__).read_bytes()).hexdigest())
    print(json.dumps(result, indent=2))
