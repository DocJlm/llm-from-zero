"""Score the frozen point lists against components in the two actual PNGs."""
from collections import deque
from itertools import permutations
import json
from math import dist
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent


def component(image, seed, color):
    if image.getpixel(seed) != color:
        raise ValueError(f"Reference point {seed} is outside a card")
    found = {seed}
    queue = deque([seed])
    while queue:
        x, y = queue.popleft()
        for nx, ny in ((x-1,y),(x+1,y),(x,y-1),(x,y+1)):
            p = (nx,ny)
            if 0<=nx<image.width and 0<=ny<image.height and p not in found and image.getpixel(p)==color:
                queue.append(p)
                found.add(p)
    return found


def pairs(points, centers):
    # Tiny scene. Enumerate one-to-one assignments of cardinality min(P,G).
    if len(points) <= len(centers):
        options = (list(enumerate(order)) for order in permutations(range(len(centers)),len(points)))
    else:
        options = (list(zip(order,range(len(centers)))) for order in permutations(range(len(points)),len(centers)))
    return min(options,key=lambda rows:sum(dist(points[i],centers[j]) for i,j in rows))


def evaluate():
    spec = json.loads((HERE/"scene.json").read_bytes())
    color = tuple(spec["card"])
    report = {}
    for scene in ("cards","empty"):
        with Image.open(HERE/(scene+".png")) as image:
            assert image.size==tuple(spec["size"]) and image.mode=="RGB"
            centers = [tuple(p) for p in spec["centers"]] if scene=="cards" else []
            masks = [component(image,p,color) for p in centers]
            all_card_pixels = {(x,y) for y in range(image.height) for x in range(image.width) if image.getpixel((x,y))==color}
            assert set().union(*masks)==all_card_pixels and sum(map(len,masks))==len(all_card_pixels)
            for case in spec["cases"]:
                if case["scene"]!=scene:
                    continue
                points = [(image.width*x/100,image.height*y/100) for x,y in case["percent"]]
                assignment = pairs(points,centers)
                hits = [(i,j) for i,j in assignment if tuple(map(round,points[i])) in masks[j]]
                if centers:
                    precision = len(hits)/len(points) if points else 0
                    recall = len(hits)/len(centers)
                    f1 = 2*len(hits)/(len(points)+len(centers))
                else:
                    precision = recall = f1 = float(not points)
                report[case["id"]] = dict(points=points,reference_count=len(centers),pairs=assignment,hits=hits,
                                          precision=precision,recall=recall,f1=f1)
    return report


if __name__ == "__main__":
    print(json.dumps(evaluate(),ensure_ascii=False,indent=2))
