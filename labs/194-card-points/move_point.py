"""Count hits after adding a third point at every integer percentage on the top row."""
from collections import Counter
from itertools import permutations
from math import dist, isclose
import json

from PIL import Image
from score_cards import HERE, component, pairs


def sweep():
    scene = json.loads((HERE/"scene.json").read_bytes())
    centers = [tuple(p) for p in scene["centers"]]
    with Image.open(HERE/"cards.png") as image:
        assert image.size == (200,100)
        masks = [component(image, p, tuple(scene["card"])) for p in centers]

    def check(percent):
        pts = [(62,24), (40,76)]
        if percent is not None:
            pts.append((2*percent,24))
        chosen = pairs(pts, centers)
        cost = sum(dist(pts[i], centers[j]) for i,j in chosen)
        hits = [(i,j) for i,j in chosen if pts[i] in masks[j]]
        alternatives = []
        for order in permutations(range(len(centers)),len(pts)):
            cost2 = sum(dist(p,centers[j]) for p,j in zip(pts,order))
            nhits = sum(p in masks[j] for p,j in zip(pts,order))
            alternatives.append((cost2,nhits))
        assert isclose(cost,min(alternatives)[0])
        winners = [n for d,n in alternatives if isclose(d,cost,rel_tol=0,abs_tol=1e-10)]
        assert set(winners)=={len(hits)}
        return dict(percent=percent, points=pts, pairs=chosen, hits=hits, cost=cost,
                    tied=len(winners), most_hits=max(n for _,n in alternatives),
                    precision=len(hits)/len(pts), recall=len(hits)/3, f1=2*len(hits)/(len(pts)+3))

    initial = check(None)
    rows = [check(x) for x in range(101)]
    counts = Counter(len(r["hits"]) for r in rows)
    return initial,rows,dict(sorted(counts.items()))


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable Python assertions")
    original,results,totals = sweep()
    print(json.dumps(dict(original=original, examples=[results[x] for x in (7,8,31,54,78,100)],
                          by_hit_count=totals), ensure_ascii=False, indent=2))
