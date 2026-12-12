"""Pairing by position, by text and by immutable row ID. Standard library only."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
from itertools import permutations
import json
from pathlib import Path
from random import Random
import re
import sys
import tarfile

HERE = Path(__file__).resolve().parent
FILES = {
    "corpus": "d1db6bd5a3637c2b184d640299f3bcfac111bd48bf245327470270f05830b7f0",
    "test_a": "824a98271592b1a119bacfa73d773d5c93f6f2b6f21982414d121ef6cd0d2633",
    "test_b": "680d728cb3519480d564210c09922b7105c41faf45789073aa070d192d9e2a62",
}


def align(left, right, field):
    """Require a bijection. Each side is a sequence of records."""
    index = {}
    for k, row in enumerate(right):
        value = row[field]
        if value in index:
            raise ValueError("ambiguous key on right")
        index[value] = k
    order = []
    for row in left:
        if row[field] not in index:
            raise ValueError("left row has no unused match")
        order.append(index.pop(row[field]))
    if index:
        raise ValueError("unused right rows")
    return order


def score(left, right, order):
    if len(left) != len(right) or sorted(order) != list(range(len(right))):
        raise ValueError("use every row exactly once")
    keys = ("word", "label", "id")
    return dict(rows=[k+1 for k in order],
                **{field: sum(a[field] == right[j][field] for a, j in zip(left, order))
                   for field in keys})


def overlap(seen, incoming):
    training = set(seen)
    hits = [key for key in incoming if key in training]
    return dict(rows=len(hits), keys=len(set(hits)))


def demo():
    cards = json.loads((HERE/"cards.json").read_bytes())
    left = cards["checks"]
    right = [left[i-1] for i in cards["export"]]
    by_id = align(left, right, "id")
    cutoff = []
    # This exhaustive search is only for six rows, never for the external data.
    for order in permutations(range(len(left))):
        if all(a["word"] == right[j]["word"] for a,j in zip(left,order)):
            cutoff.append(score(left,right,order))
    training = [tuple(pair) for pair in cards["train"]]
    pairs = [(r["word"],r["label"]) for r in left]
    return dict(position=score(left,right,range(len(left))), by_id=score(left,right,by_id),
                same_words=cutoff, word_overlap=overlap([s for s,_ in training], [s for s,_ in pairs]),
                pair_overlap=overlap(training,pairs))


def read_members(path, role, expected):
    # Check compressed bytes before interpreting any input. Never extract to disk.
    with path.open("rb") as handle:
        h = sha256()
        for buf in iter(lambda: handle.read(1<<20), b""):
            h.update(buf)
        if h.hexdigest() != FILES[role]:
            raise ValueError(f"{role} SHA-256 mismatch")
        handle.seek(0)
        with tarfile.open(fileobj=handle, mode="r:*") as archive:
            result = {}
            for name in expected:
                entry = archive.getmember(name)
                if not entry.isfile() or entry.size > 40_000_000:
                    raise ValueError("not a regular corpus member")
                with archive.extractfile(entry) as src:
                    b = src.read()
                if not b.endswith(b"\n"):
                    raise ValueError("unexpected final newline")
                result[name] = b[:-1].decode("utf8").split("\n")
            return result


# Independent expression of this assignment's preprocessing rules.
HALF = str.maketrans({0x3000: 32, **{c:c-0xfee0 for c in range(0xff01,0xff5f)}})
PARENS = re.compile(r"\([^()]*\)")
EN = str.maketrans({c:f" {c} " for c in '.,;!?()"'})
ZH = str.maketrans({c:f" {c} " for c in '。,;!?()"~「」'})
CJK = str.maketrans('“”','""',' —_')


def clean_english(raw):
    s = PARENS.sub("", raw.strip()).replace("-", "")
    return " ".join(s.translate(EN).split())


def clean_chinese(raw):
    s = PARENS.sub("", raw.strip().translate(HALF))
    return " ".join(s.translate(CJK).translate(ZH).split())


def cleaned(corpus):
    source, target = corpus["raw.en"], corpus["raw.zh"]
    for raw_en,raw_zh in zip(source,target,strict=True):
        x,y = clean_english(raw_en),clean_chinese(raw_zh)
        a,b = len(x.split()),len(y)
        if 1 <= min(a,b) and max(a,b) <= min(1000, 9*min(a,b)):
            yield x,y


def tests_report(first, second):
    a = read_members(first,"test_a",["test/test.en","test/test.zh"])
    b = read_members(second,"test_b",["test.en","test.zh"])
    x,y = a["test/test.en"], b["test.en"]
    ca, cb = Counter(x), Counter(y)
    if ca != cb:
        raise ValueError("different input multiplicities")
    return dict(rows=len(x), distinct=len(ca), by_position=sum(s==t for s,t in zip(x,y,strict=True)),
                unambiguous=sum(n == 1 for n in ca.values()),
                duplicate_counts=sorted(n for n in ca.values() if n>1),
                placeholder_only=a["test/test.zh"] == b["test.zh"] == ["。"]*len(x))


def corpus_report(path):
    raw = read_members(path, "corpus", ["raw.en","raw.zh"])
    count = len(raw["raw.en"])
    rows = list(cleaned(raw))
    del raw
    # This is the original rank-per-row convention, not a permutation of the rows.
    rank = list(range(len(rows)))
    Random(73).shuffle(rank)
    valid_ids = {i for i,r in enumerate(rank) if r/len(rows) >= .99}
    valid = [row for i,row in enumerate(rows) if i in valid_ids]
    train = [row for i,row in enumerate(rows) if i not in valid_ids]
    order = sha256(bytes(int(i in valid_ids) for i in range(len(rows)))).hexdigest()
    return dict(raw=count,retained=len(rows),train=len(train),valid=len(valid),
                membership_sha256=order, pair=overlap(train,valid),
                source=overlap((x for x,_ in train),(x for x,_ in valid)),
                target=overlap((y for _,y in train),(y for _,y in valid)))


def main():
    parser = ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--corpus", type=Path, help="pinned training archive")
    modes.add_argument("--tests", type=Path, nargs=2, metavar=("A", "B"))
    modes.add_argument("--check", action="store_true", help="verify the six-card demo only")
    args = parser.parse_args()
    name, result = "cards", None
    if args.tests:
        name, result = "tests", tests_report(*args.tests)
    elif args.corpus:
        name, result = "corpus", corpus_report(args.corpus)
    else:
        result = demo()
    if args.tests or args.corpus or args.check:
        saved = json.loads((HERE/"results.json").read_bytes())
        if saved[name] != result:
            raise SystemExit("Mismatch: " + name)
    if args.check:
        print("OK: six cards and all compatible orders")
    else:
        sys.stdout.buffer.write((json.dumps(result, indent=2)+"\n").encode())


if __name__=="__main__":
    main()
