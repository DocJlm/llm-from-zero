"""Cross-check the ranking with uncompressed signs and per-file maxima."""
from decimal import Decimal, localcontext
from itertools import product
import math
import struct
from run import encode, evaluate, load


def reference_score(a, b, width, fmt):
    a, b = a[:width], b[:width]
    if fmt == 'binary':
        return -sum((x > 0) != (y > 0) for x, y in zip(a, b))
    with localcontext() as ctx:
        ctx.prec = 50
        norm_product = Decimal(sum(x*x for x in a) * sum(y*y for y in b)).sqrt()
        return float(Decimal(sum(x*y for x, y in zip(a, b))) / norm_product)


def main():
    data = load()
    chunks, queries = data['chunks'], data['queries']
    assert len(chunks) == 6 and len({c['file'] for c in chunks}) == 5
    assert len({c['id'] for c in chunks}) == 6
    assert all(len(row['vector']) == 16 for row in chunks + queries)
    assert encode([1,-1,-1,-1,-1,-1,-1,1], 8, 'binary') == bytes([129])
    for q, width, fmt, k in product(queries, (8,16), ('float32','binary'), (1,2,3)):
        row = evaluate(chunks, q, width, fmt, k)
        scores = {c['id']: reference_score(q['vector'], c['vector'], width, fmt) for c in chunks}
        best_by_file = {}
        for c in chunks:
            pair = (-scores[c['id']], c['id'])
            if c['file'] not in best_by_file or pair < best_by_file[c['file']]:
                best_by_file[c['file']] = pair
        files = sorted(best_by_file, key=best_by_file.get)
        assert row['files'] == files and len(set(files)) == 5
        assert [c['id'] for c in row['chunks']] == sorted(scores, key=lambda rid:(-scores[rid], rid))
        assert all(c['score'] == round(scores[c['id']], 8) for c in row['chunks'])
        ranks = [files.index(f)+1 for f in q['relevant'] if f in files[:k]]
        dcg = sum(1 / math.log2(1+r) for r in ranks)
        ideal = sum(1 / math.log2(1+r) for r in range(1, min(k,len(q['relevant']))+1))
        assert row['recall'] == round(len(ranks)/len(q['relevant']), 8)
        assert row['ndcg'] == round(dcg/ideal, 8)
        payload = (struct.pack('<'+'f'*width, *q['vector'][:width]) if fmt=='float32'
                   else encode(q['vector'], width, fmt))
        assert len(payload) == row['payload_bytes_per_chunk']
    print('36 query, prefix, format and cutoff combinations checked against independent scores and per-file ranking.')


if __name__ == '__main__':
    main()
