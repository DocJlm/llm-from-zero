"""Trace MED/CISI hits by document ID, with optional verification against the original judgments."""
import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import tarfile

ROOT = Path(__file__).resolve().parents[2]
REPORT = ROOT / "research/reading/lsi-collections-20261212.json"
DIMENSIONS = (10, 20, 50, 100)
SIZES = {"MED": (30, 1033), "CISI": (35, 1460)}


def judgments(name, cache, source):
    """Read only the relevance file, without unpacking the source archive."""
    archive = cache / (name.lower() + ".tar.gz")
    raw = archive.read_bytes()
    if sha256(raw).hexdigest() != source["sha256"]:
        raise ValueError(f"Unexpected source archive: {archive}")
    member = name + ".REL"
    with tarfile.open(fileobj=BytesIO(raw), mode="r:gz") as files:
        labels = files.extractfile(member).read()
    if sha256(labels).hexdigest() != source["members"][member]:
        raise ValueError(f"Unexpected judgments: {member}")
    known = {}
    for line in labels.decode("ascii").splitlines():
        if not line.strip():
            continue
        fields = line.split()
        query = int(fields[0])
        doc = int(fields[2] if name == "MED" else fields[1])
        known.setdefault(query, set()).add(doc)
    return known


def collect(report, cache=None):
    """Join the five ranked lists on query ID. A positive rank is one-based."""
    view = {}
    for name, (size, documents) in SIZES.items():
        data = report["collections"][name]
        known = judgments(name, cache, data["source"]) if cache is not None else None
        results = data["results"]
        cases = [{"order": {}, "labels": {}} for _ in range(size)]
        for method in ("term", *map(str, DIMENSIONS)):
            rows = results[method]["records"]
            if len(rows) != size:
                raise ValueError(f"{name}/{method}: wrong query count")
            total = 0
            for qid, row in enumerate(rows, 1):
                case = cases[qid - 1]
                key = f"{name}/{method}/{qid}"
                if row["query"] != qid:
                    raise ValueError(f"{key}: unexpected query ID")
                count = case.setdefault("positives", row["positives"])
                ranks = row["positive_ranks"]
                if not (0 < count == row["positives"] == len(ranks) <= documents):
                    raise ValueError(f"{key}: inconsistent denominator")
                if sorted(set(ranks)) != ranks or ranks[0] < 1 or ranks[-1] > documents:
                    raise ValueError(f"{key}: invalid positive ranks")
                order = row["first_ten"]
                if len(order) != 10 or len(set(order)) != 10 or not all(1 <= doc <= documents for doc in order):
                    raise ValueError(f"{key}: expected ten different document IDs")
                if known is not None and count != len(known[qid]):
                    raise ValueError(f"{key}: denominator differs from judgments")
                case["order"][method] = order
                hits = 0
                for position, doc in enumerate(order, 1):
                    hit = position in ranks
                    if case["labels"].setdefault(doc, hit) != hit:
                        raise ValueError(f"{key}: contradictory label for document {doc}")
                    if known is not None and hit != (doc in known[qid]):
                        raise ValueError(f"{key}: source disagrees on document {doc}")
                    hits += hit
                if hits != row["hits"]:
                    raise ValueError(f"{key}: wrong hit count")
                total += hits
            if total != results[method]["hits_at_10"]:
                raise ValueError(f"{name}/{method}: wrong aggregate")
        for case in cases:
            case["matched"] = sorted(doc for doc, hit in case.pop("labels").items() if hit)
        view[name] = cases
    return view


def compare(case, dimensions, depth):
    baseline = case["order"]["term"][:depth]
    projected = case["order"][str(dimensions)][:depth]
    relevant = set(case["matched"])
    before = [doc for doc in baseline if doc in relevant]
    after = [doc for doc in projected if doc in relevant]
    return dict(positives=case["positives"], depth=depth, term=baseline, projected=projected,
                term_hits=before, projected_hits=after,
                kept=[doc for doc in after if doc in before],
                gained=[doc for doc in after if doc not in before],
                lost=[doc for doc in before if doc not in after])


def summarize(cases, dimensions, depth):
    pairs = [compare(case, dimensions, depth) for case in cases]
    deltas = [len(pair["projected_hits"]) - len(pair["term_hits"]) for pair in pairs]
    return dict(queries=len(pairs), slots=len(pairs)*depth,
                term_hits=sum(len(pair["term_hits"]) for pair in pairs),
                projected_hits=sum(len(pair["projected_hits"]) for pair in pairs),
                improved=sum(change > 0 for change in deltas),
                tied=deltas.count(0), declined=sum(change < 0 for change in deltas),
                tied_but_changed=sum(not delta and bool(pair["gained"])
                                     for delta, pair in zip(deltas, pairs, strict=True)))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--collection", choices=SIZES, default="MED")
    parser.add_argument("--query", type=int, default=1)
    parser.add_argument("--dimensions", type=int, choices=DIMENSIONS, default=100)
    parser.add_argument("--depth", type=int, choices=range(1, 11), default=10)
    parser.add_argument("--report", type=Path, default=REPORT)
    parser.add_argument("--cache", type=Path, help="Also verify every returned ID against MED.REL and CISI.REL")
    args = parser.parse_args()
    size, _ = SIZES[args.collection]
    if not 1 <= args.query <= size:
        parser.error(f"Use a query from 1 to {size} for {args.collection}")
    view = collect(json.loads(args.report.read_bytes()), args.cache)
    cases = view[args.collection]
    row = compare(cases[args.query - 1], args.dimensions, args.depth)
    summary = summarize(cases, args.dimensions, args.depth)
    print(json.dumps(dict(collection=args.collection, query=args.query, dimensions=args.dimensions,
                          row=row, summary=summary), indent=2))
