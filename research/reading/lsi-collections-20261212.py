"""Controlled variant of the MED and CISI comparison, with an explicit vocabulary policy."""
import argparse
from collections import Counter, defaultdict
from hashlib import sha256
from io import BytesIO
import json
from math import ceil
from pathlib import Path
import re
import tarfile
from urllib.request import urlopen

import numpy as np


ROOT = Path(__file__).resolve().parents[2]
SOURCES = {
    "MED": ("medl/med.tar.gz", "07478afc5370ba3dfa66c8c1994ea56a2341cea8584af619a63eb51c31f26f1e", 1033, 30, 30),
    "CISI": ("cisi/cisi.tar.gz", "bddb284e19369d153dad90770ae897e19221b0bc50e1329b5a702aa56f5e8483", 1460, 112, 35),
}
DIMS = (10, 20, 50, 100)


def load(name, cache, fetch):
    source, expected, n_docs, n_queries, count = SOURCES[name]
    url = "https://ir.dcs.gla.ac.uk/resources/test_collections/" + source
    path = cache / Path(source).name
    if fetch and not path.exists():
        with urlopen(url, timeout=60) as response:
            raw = response.read()
        if sha256(raw).hexdigest() != expected:
            raise ValueError(f"Source archive changed for {name}")
        cache.mkdir(exist_ok=True, parents=True)
        path.write_bytes(raw)
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != expected:
        raise ValueError(f"Bad archive: {name}")
    with tarfile.open(fileobj=BytesIO(raw), mode="r:gz") as archive:
        parts = {p.name: archive.extractfile(p).read() for p in archive if p.isfile()}
    source_info = dict(url=url, sha256=expected, members={key:sha256(value).hexdigest() for key,value in parts.items()})

    def records(extension, total, tags):
        lines = parts[name + "." + extension].decode("ascii").replace("\r", "")
        groups = re.split(r"(?m)^\.I +(\d+) *$", lines)
        assert not groups[0].strip() and len(groups) == 2 * total + 1
        output = []
        for index, (number, chunk) in enumerate(zip(groups[1::2], groups[2::2], strict=True), 1):
            assert int(number) == index
            fields = re.split(r"(?m)^\.([A-Z]) *$", chunk)
            pairs = list(zip(fields[1::2], fields[2::2], strict=True))
            selected = [value for tag, value in pairs if tag in tags]
            assert [tag for tag,_ in pairs if tag in tags] == tags
            output.append(Counter(re.findall("[a-z]+", " ".join(selected).lower())))
        return output

    docs = records("ALL", n_docs, ["T","W"] if name == "CISI" else ["W"])
    queries = records("QRY", n_queries, ["W"])
    relevant = defaultdict(set)
    for line in parts[name+".REL"].splitlines():
        if not line.strip():
            continue
        fields = line.split()
        qid = int(fields[0])
        doc = int(fields[1 if name == "CISI" else 2])
        assert 1 <= qid <= n_queries and 1 <= doc <= n_docs and doc not in relevant[qid]
        relevant[qid].add(doc)
    if name == "MED":
        old = {tuple(map(int,line.split()[:2])) for line in parts["MED.REL.OLD"].splitlines() if line.strip()}
        assert old == {(qid,doc) for qid in relevant for doc in relevant[qid]}
        source_info["old_and_current_pairs_agree"] = True
    assert all(relevant[qid] for qid in range(1, count+1))
    source_info.update(documents=n_docs, queries=n_queries, queries_with_judgments=len(relevant),
                       evaluated=count, positives=sum(len(relevant[i]) for i in range(1,count+1)))
    return docs, queries[:count], [relevant[i] for i in range(1,count+1)], source_info


def vectors(items, vocabulary):
    matrix = np.zeros((len(items),len(vocabulary)), dtype=np.float64)
    for i,counts in enumerate(items):
        for word, frequency in counts.items():
            if word in vocabulary:
                matrix[i,vocabulary[word]] = frequency
    return matrix


def metrics(scores, relevant):
    records = []
    for idx, (row, gold) in enumerate(zip(scores, relevant, strict=True), 1):
        # Stable tie breaking by ascending document number at 12 decimal places.
        order = np.argsort(-np.round(row,12), kind="stable") + 1
        positive_ranks = [k for k, doc in enumerate(order.tolist(), 1) if doc in gold]
        assert len(positive_ranks) == len(gold)
        curve = [ceil(r*len(gold)/10) / positive_ranks[ceil(r*len(gold)/10)-1] for r in range(1,10)]
        records.append(dict(query=idx, positives=len(gold), first_ten=order[:10].tolist(),
                            hits=sum(rank<=10 for rank in positive_ranks), positive_ranks=positive_ranks,
                            first_reach_precision=[round(x,9) for x in curve]))
    hits = sum(entry["hits"] for entry in records)
    means = np.mean([r["first_reach_precision"] for r in records],axis=0)
    return dict(hits_at_10=hits, mean_precision_at_10=round(hits/(10*len(records)),8),
                mean_nine=round(float(means.mean()),8), records=records)


def compare(name, cache, fetch):
    docs, queries, gold, source = load(name, cache, fetch)
    df = Counter(word for counts in docs for word in counts)
    terms = sorted(w for w, freq in df.items() if 2 <= freq <= len(docs)//2)
    vocab = {w:i for i,w in enumerate(terms)}
    matrix = vectors(docs, vocab)
    questions = vectors(queries, vocab)
    assert np.all(matrix.sum(axis=1)) and np.all(questions.sum(axis=1))

    def units(rows):
        lengths = np.linalg.norm(rows, axis=1)
        assert min(lengths) > 1e-10
        return rows / lengths[:,None]

    raw = units(questions) @ units(matrix).T
    results = {"term":metrics(raw, gold)}
    gram = matrix @ matrix.T
    values, directions = np.linalg.eigh(gram)
    axes = directions[:,::-1][:,:max(DIMS)]
    scales = np.sqrt(values[::-1][:max(DIMS)])
    components = (matrix.T @ axes) / scales
    np.testing.assert_allclose(components.T @ components, np.eye(max(DIMS)), atol=1e-10)
    document_vectors = axes * scales
    np.testing.assert_allclose(document_vectors, matrix @ components, atol=1e-10)
    query_vectors = questions @ components
    for k in DIMS:
        scores = units(query_vectors[:,:k]) @ units(document_vectors[:,:k]).T
        results[str(k)] = metrics(scores, gold)
    return dict(source=source, vocabulary_size=len(terms), nonzeros=int(np.count_nonzero(matrix)),
                features_sha256=sha256("\n".join(terms).encode()).hexdigest(),
                term_counts_bytes=matrix.nbytes, gram_bytes=gram.nbytes, results=results)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Checks require assertions")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path, default=ROOT / ".references/lsa-20261212")
    parser.add_argument("--fetch", action="store_true")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    results = {name:compare(name,args.cache,args.fetch) for name in SOURCES}
    for name, run in results.items():
        print(name,run["vocabulary_size"],run["source"]["positives"],
              [(k,r["hits_at_10"],r["mean_nine"]) for k,r in run["results"].items()])
    report = dict(numpy=np.__version__, policy="ASCII letters, lowercase, 2 <= DF <= N/2; no stemming or stoplist",
                  source_script_sha256=sha256(Path(__file__).read_bytes()).hexdigest(), collections=results)
    with args.out.open("x",encoding="utf-8",newline="\n") as stream:
        json.dump(report,stream,indent=2,allow_nan=False)
        stream.write("\n")
