"""Rank artificial chunk vectors, pool by best chunk per file, then score the first k files."""
import argparse
import json
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent


def encode(vector, width, format_name):
    values = vector[:width]
    if format_name == 'float32':
        return values
    # Lab convention: coordinate 0 is the most significant bit; positive encodes 1.
    return bytes(sum((x > 0) << (7 - j) for j, x in enumerate(values[i:i + 8]))
                 for i in range(0, width, 8))


def score(query, candidate, format_name):
    if format_name == 'binary':
        return -sum((a ^ b).bit_count() for a, b in zip(query, candidate))
    return sum(a*b for a, b in zip(query, candidate)) / (math.hypot(*query)*math.hypot(*candidate))


def evaluate(chunks, query, width, format_name, k):
    encoded = encode(query['vector'], width, format_name)
    ranked = []
    for chunk in chunks:
        other = encode(chunk['vector'], width, format_name)
        ranked.append((score(encoded, other, format_name), chunk['id'], chunk['file']))
    ranked.sort(key=lambda row: (-row[0], row[1]))
    files = list(dict.fromkeys(row[2] for row in ranked))
    relevant = set(query['relevant'])
    hits = [name in relevant for name in files[:k]]
    gain = sum(hit / math.log2(i+2) for i, hit in enumerate(hits))
    ideal = sum(1 / math.log2(i+2) for i in range(min(k, len(relevant))))
    return dict(query=query['id'], width=width, format=format_name, k=k,
                payload_bytes_per_chunk=width*4 if format_name=='float32' else width//8,
                chunks=[{'id': rid, 'file': file, 'score': round(s, 8)} for s,rid,file in ranked],
                files=files, recall=round(sum(hits)/len(relevant), 8), ndcg=round(gain/ideal, 8))


def load():
    return json.loads((HERE/'fixtures.json').read_bytes())


if __name__ == '__main__':
    data = load()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--query', choices=[q['id'] for q in data['queries']], default='count')
    parser.add_argument('--width', type=int, choices=[8, 16], default=8)
    parser.add_argument('--format', choices=['float32','binary'], default='binary')
    parser.add_argument('--k', type=int, choices=[1, 2, 3], default=2)
    args = parser.parse_args()
    query = next(q for q in data['queries'] if q['id'] == args.query)
    result = evaluate(data['chunks'], query, args.width, args.format, args.k)
    print(json.dumps(result, ensure_ascii=False, indent=2))
