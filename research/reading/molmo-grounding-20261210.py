"""Exercise the fixed Molmo point scorer, Molmo2 card decoder, and published tensor headers."""
import ast
from collections import Counter, defaultdict
from hashlib import sha256
from itertools import permutations
import json
from math import dist, isclose, prod
from pathlib import Path
import re
from typing import List, Tuple

import numpy as np
from scipy.optimize import linear_sum_assignment
from scipy.spatial.distance import cdist

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / ".references/molmo-grounding"
SIZE = (200, 100)
CENTERS = [(40, 24), (132, 24), (40, 76)]
BOXES = [(16, 8, 64, 40), (108, 8, 156, 40), (16, 60, 64, 92)]


def select(source, names, scope):
    nodes = [n for n in ast.parse(source).body if getattr(n, "name", None) in names
             or isinstance(n, ast.Assign) and ast.unparse(n.targets[0]) in names]
    exec(compile(ast.Module(body=nodes, type_ignores=[]), "<selected upstream definitions>", "exec"), scope)


def tags(coordinates):
    pairs = " ".join(f'x{i}="{x:g}" y{i}="{y:g}"' for i, (x, y) in enumerate(coordinates, 1))
    return f'<points {pairs} alt="cards">cards</points>'


def matching(points):
    # Independent scalar enumeration, limited to this three-region exercise.
    n = min(len(points), len(CENTERS))
    choices = [(sum(dist(points[i], CENTERS[j]) for i, j in zip(ix, jx)), list(zip(ix, jx)))
               for ix in permutations(range(len(points)), n) for jx in permutations(range(len(CENTERS)), n)]
    _, pairs = min(choices)
    hits = []
    for i, j in pairs:
        x, y = map(round, points[i])
        left, top, right, bottom = BOXES[j]
        if left <= x < right and top <= y < bottom:
            hits.append([i, j])
    return hits


def pointing():
    a = BASE / "src/olmo"
    env = dict(np=np, re=re, defaultdict=defaultdict, Evaluator=object, Tuple=Tuple, List=List,
               linear_sum_assignment=linear_sum_assignment, cdist=cdist, mean_metric=lambda xs: float(np.mean(xs)))
    select((a/"util.py").read_bytes(), {"extract_points"}, env)
    select((a/"eval/evaluators.py").read_bytes(), {"PointingEval", "compute_precision","compute_recall",
           "f1_score","is_point_in_region","is_valid_format"}, env)
    class Decoder:
        def __init__(self, text):
            self.text = text

        def decode(self, sequence):
            assert sequence.tolist() == [1]
            return self.text
    masks = []
    for left,top,right,bottom in BOXES:
        mask = np.zeros(SIZE[::-1], dtype=bool)
        mask[top:bottom,left:right] = True
        masks.append(mask)
    cases = {"one_each":[(20,24),(66,24),(20,76)], "repeated":[(20,24),(29,24),(20,76)],
             "missing":[(20,24),(20,76)], "extra":[(20,24),(66,24),(20,76),(89,76)],
             "right_edge":[(20,24),(100,24),(20,76)], "count_only":[], "empty_scene":[],
             "empty_with_guess":[(20,24)]}
    out = {}
    for name, coords in cases.items():
        refs, areas = ([], []) if name.startswith("empty") else (CENTERS, masks)
        text = tags(coords) if coords else ("3" if name == "count_only" else "none")
        predictions = dict(predictions=[np.array([1, -1])], prompts=[np.array([0])])
        native = env["PointingEval"]()([dict(points=refs, masks=areas,image_size=SIZE)], predictions, Decoder(text))
        points = [p.tolist() for p in env["extract_points"](text, *SIZE)]
        expected_pixels = [[x*SIZE[0]/100, y*SIZE[1]/100] for x,y in coords]
        np.testing.assert_allclose(points, expected_pixels, rtol=0, atol=1e-12)
        hits = matching(points) if refs and points else []
        if not refs:
            expected = [float(not points)] * 3
        else:
            p = len(hits) / len(points) if points else 0
            r = len(hits) / len(refs)
            expected = [p, r, 2*p*r/(p+r) if p+r else 0]
        assert all(isclose(native[k],v,abs_tol=1e-9) for k,v in zip(("precision","recall","f1"),expected))
        out[name] = dict(text=text, decoded=points, truth=refs, scalar_hits=hits, native=native)
    return out


def moving():
    card = (BASE/"Molmo2-8B/README.md").read_text(encoding="utf8")
    block = next(b for b in re.findall(r"```(?:python)?\s*\n(.*?)```", card,re.S) if "def extract_video_points(" in b)
    env = dict(re=re)
    select(block,{"COORD_REGEX","FRAME_REGEX","POINTS_REGEX","_points_from_num_str","extract_video_points"},env)
    text = '<tracks coords="0.0 1 200 240 2 660 240;0.5 1 250 260 2 610 250"/>'
    result = env["extract_video_points"](text, *SIZE, extract_ids=True)
    assert result == [(0.0,"1",40,24),(0.0,"2",132,24),(0.5,"1",50,26),(0.5,"2",122,25)]
    return dict(text=text, time_id_x_y=result)


def sizes():
    result = {}
    for index_file in sorted(BASE.glob("*/model.safetensors.index.json")):
        folder=index_file.parent
        index=json.loads(index_file.read_bytes())
        mapping=index["weight_map"]
        tensors={}
        types=Counter()
        payload=0
        parts={}
        for shard in sorted(set(mapping.values())):
            raw=(folder/"headers"/(shard+".header")).read_bytes()
            assert int.from_bytes(raw[:8],"little")==len(raw)-8
            header=json.loads(raw[8:])
            header.pop("__metadata__",None)
            assert set(header)=={k for k,s in mapping.items() if s==shard}
            offset=0
            for key,entry in sorted(header.items(),key=lambda t:t[1]["data_offsets"]):
                left,right=entry["data_offsets"]
                assert left==offset and key not in tensors
                count=prod(entry["shape"])
                assert right-left==count*{"F32":4,"BF16":2,"F16":2,"I64":8}[entry["dtype"]]
                tensors[key]=count
                types[entry["dtype"]]+=count
                offset=right
            payload+=offset
            parts[shard]=dict(header_sha256=sha256(raw).hexdigest(),tensor_bytes=offset)
        assert set(tensors)==set(mapping) and payload==index["metadata"]["total_size"]
        result[folder.name]=dict(tensors=len(tensors),elements=sum(tensors.values()),types=types,payload=payload,
                                 shards=parts)
    assert len(result)==3
    return result


if __name__ == "__main__":
    assert __debug__
    report=dict(size=SIZE, boxes=BOXES, centers=CENTERS, point_scores=pointing(), video=moving(), headers=sizes(),
                scope="Original synthetic coordinates and references. Fixed PointingEval with lookup decoder and arithmetic metric wrapper; original card parser. Only checkpoint headers and indexes, no model forward pass.")
    Path(__file__).with_suffix(".json").write_bytes((json.dumps(report,indent=2,ensure_ascii=False)+"\n").encode())
    print({k:v["native"]["f1"] for k,v in report["point_scores"].items()})
    print([(k,v["tensors"],v["payload"]) for k,v in report["headers"].items()])
