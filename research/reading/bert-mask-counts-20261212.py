"""Run the identified prediction selector against original, small teaching inputs."""
import argparse
import ast
from collections import namedtuple
from hashlib import sha256
import json
from pathlib import Path
import random
import sys
from types import SimpleNamespace
from urllib.request import urlopen

REV = "eedf5716ce1268e56f0a50264a88cafad334ac61"
URL = f"https://raw.githubusercontent.com/google-research/bert/{REV}/create_pretraining_data.py"
EXPECTED = "7c3df7749e6327f85fdd00adaf6ed55d6399ee58d3d844d2281db60b36129b21"
SNAP = Path(__file__).resolve().parents[2] / ".references/leedl-hw7-original-20261212/create_pretraining_data.py"


def selector(fetch):
    if fetch and not SNAP.exists():
        with urlopen(URL, timeout=45) as response:
            data = response.read()
        if sha256(data).hexdigest() != EXPECTED:
            raise ValueError("Downloaded source differs")
        SNAP.parent.mkdir(parents=True, exist_ok=True)
        SNAP.write_bytes(data)
    data = SNAP.read_bytes()
    if sha256(data).hexdigest() != EXPECTED:
        raise ValueError("Unexpected source digest")
    method, = [node for node in ast.parse(data).body if isinstance(node, ast.FunctionDef)
               and node.name == "create_masked_lm_predictions"]
    flags = SimpleNamespace(do_whole_word_mask=False)
    namespace = {"FLAGS": flags, "MaskedLmInstance": namedtuple("MaskedLmInstance", ["index", "label"])}
    exec(compile(ast.Module(body=[method], type_ignores=[]), str(SNAP), "exec"), namespace)
    return namespace[method.name], flags


class FixedDraw:
    """Keep candidate order and choose a prescribed branch of the upstream selector."""

    def __init__(self, draws, replacement):
        self.draws = iter(draws)
        self.replacement = replacement

    def shuffle(self, groups):
        pass

    def random(self):
        return next(self.draws)

    def randint(self, left, right):
        assert left <= self.replacement <= right
        return self.replacement


def measure(fetch):
    select, flags = selector(fetch)
    vocab = ["柜", "车", "[MASK]"]
    pair = ["[CLS]", "柜", "[SEP]", "车", "[SEP]"]
    branches = []
    for name, draws, entry, expected in [
        ("mask", [0.1], 0, "[MASK]"), ("keep", [0.9, 0.3], 0, "柜"),
        ("random_same", [0.9, 0.7], 0, "柜"), ("random_other", [0.9, 0.7], 1, "车"),
        ("random_mask", [0.9, 0.7], 2, "[MASK]"),
    ]:
        output, positions, labels = select(pair, 0.15, 20, vocab, FixedDraw(draws, entry))
        assert positions == [1] and labels == ["柜"] and output[1] == expected
        branches.append(dict(branch=name, output=output[1], positions=positions, labels=labels))

    grouped = ["[CLS]", "取", "##件", "[SEP]", "提", "##货", "[SEP]"]
    groups = []
    for whole in (False, True):
        flags.do_whole_word_mask = whole
        counts = []
        touched = set()
        for seed in range(64):
            _, positions, labels = select(grouped, 0.15, 20, vocab, random.Random(seed))
            assert [grouped[i] for i in positions] == labels
            counts.append(len(positions))
            touched.update(positions)
        assert set(counts) == ({0} if whole else {1})
        groups.append(dict(whole_word=whole, seeds=len(counts), per_input=counts[0],
                           touched=sorted(touched)))

    flags.do_whole_word_mask = False
    lengths = []
    for length, limit, expected in [(10, 20, 2), (128, 20, 19), (512, 20, 20), (512, 80, 77)]:
        tokens = ["[CLS]", "柜", "[SEP]"] + ["车"] * (length-4) + ["[SEP]"]
        _, positions, labels = select(tokens, 0.15, limit, vocab, random.Random(11))
        assert len(positions) == len(set(positions)) == expected
        assert labels == [tokens[i] for i in positions] and not {"[CLS]", "[SEP]"} & set(labels)
        lengths.append(dict(length=length, eligible=length-3, limit=limit, predictions=len(labels)))
    shapes = {str(width): steps*256*width for width, steps in [(128, 900_000), (512, 100_000)]}
    return dict(revision=REV, url=URL, sha256=EXPECTED, python=sys.version.split()[0],
                execution="Extracted upstream selector, synthetic token lists, no model or TFRecord writer",
                branches=branches, grouped=groups, length_limits=lengths, configured_position_slots=shapes)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fetch", action="store_true")
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    raw = json.dumps(measure(args.fetch), ensure_ascii=False, indent=2) + "\n"
    if args.out:
        args.out.write_bytes(raw.encode())
    else:
        print(raw, end="")
