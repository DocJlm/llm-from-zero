"""Check the historical collection variant by direct SVD, and rejoin every saved top ten with qrels."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
from importlib import import_module
import json
from pathlib import Path
import tarfile

import numpy as np

trial = import_module("lsi-collections-20261212")
REFERENCE = Path(trial.__file__).with_suffix(".json")


def check(name, record, cache):
    docs, queries, gold, source = trial.load(name, cache, False)
    assert source == record["source"]
    archive = cache / Path(source["url"]).name
    positive = set()
    with tarfile.open(archive) as files:
        for line in files.extractfile(name+".REL").read().decode("ascii").splitlines():
            if not line.strip():
                continue
            qid, second, third, grade = line.split()
            if name == "MED":
                assert second == "0" and grade == "1"
                positive.add((int(qid), int(third)))
            else:
                assert third == "0" and grade == "0.000000"
                positive.add((int(qid), int(second)))
    positions = 0
    for run in record["results"].values():
        total = 0
        for item in run["records"]:
            assert len(set(item["first_ten"])) == 10
            ranks = [pos for pos, doc in enumerate(item["first_ten"], 1) if (item["query"], doc) in positive]
            assert ranks == [rank for rank in item["positive_ranks"] if rank <= 10]
            assert len(ranks) == item["hits"]
            total += len(ranks)
            positions += 10
        assert total == run["hits_at_10"]

    df = Counter(term for doc in docs for term in doc)
    terms = sorted(term for term in df if df[term] >= 2 and 2*df[term] <= len(docs))
    vocab = {term:i for i,term in enumerate(terms)}
    matrix = trial.vectors(docs, vocab).T
    inputs = trial.vectors(queries, vocab)
    basis, values, _ = np.linalg.svd(matrix, full_matrices=False)
    checked = {}
    for k in trial.DIMS:
        space = basis[:, :k]
        rows = matrix.T @ space
        questions = inputs @ space
        similarity = (questions @ rows.T) / np.outer(np.linalg.norm(questions, axis=1),
                                                      np.linalg.norm(rows, axis=1))
        result = trial.metrics(similarity, gold)
        assert result == record["results"][str(k)], (name, k)
        checked[str(k)] = len(result["records"])
    base = record["results"]["term"]["records"]
    reduced = record["results"]["100"]["records"]
    delta = [b["hits"] - a["hits"] for a,b in zip(base, reduced, strict=True)]
    return dict(top_ten_positions=positions, direct_svd_query_records=checked,
                singular_values_100_and_101=values[99:101].tolist(), delta_hits_at_10=delta,
                wins=sum(x>0 for x in delta), ties=delta.count(0), losses=sum(x<0 for x in delta))


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("cache", type=Path)
    parser.add_argument("repeat", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    data = REFERENCE.read_bytes()
    assert data == args.repeat.read_bytes()
    original = json.loads(data)
    assert sha256(Path(trial.__file__).read_bytes()).hexdigest() == original["source_script_sha256"]
    checked = {k:check(k,v,args.cache) for k,v in original["collections"].items()}
    report = dict(equal_replay_sha256=sha256(data).hexdigest(), numpy=np.__version__, collections=checked)
    with args.out.open("x", encoding="utf-8", newline="\n") as f:
        json.dump(report, f, indent=2)
        f.write("\n")
    print([(name,row["top_ten_positions"],row["wins"],row["ties"],row["losses"]) for name,row in checked.items()])
