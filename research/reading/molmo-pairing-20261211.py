"""Check all ordered submissions against the fixed upstream scorer and the reader exercise."""
from collections import defaultdict
from hashlib import sha256
from importlib import import_module
from itertools import permutations
from math import isclose
from pathlib import Path
import json
import re
import sys
from typing import List, Tuple

import numpy as np
from scipy.optimize import linear_sum_assignment
from scipy.spatial.distance import cdist

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0,str(ROOT/"labs/194-card-points"))
from move_point import sweep

old = import_module("molmo-grounding-20261210")


def run():
    manifest = json.loads((ROOT/"research/manifests/molmo-grounding-20261210.json").read_bytes())
    env = dict(np=np, re=re, defaultdict=defaultdict, Evaluator=object, Tuple=Tuple, List=List,
               linear_sum_assignment=linear_sum_assignment, cdist=cdist, mean_metric=lambda xs:float(np.mean(xs)))
    sources = {}
    for name,nodes in [
        ("src/olmo/util.py",{"extract_points"}),
        ("src/olmo/eval/evaluators.py",{"PointingEval","compute_precision","compute_recall","f1_score",
                                        "is_point_in_region","is_valid_format"})]:
        data = (old.BASE/name).read_bytes()
        sources[name] = sha256(data).hexdigest()
        assert sources[name] == manifest["sources"][name]["sha256"]
        old.select(data,nodes,env)
    class Decoder:
        def decode(self, sequence):
            assert sequence.tolist()==[1]
            return self.text

    masks = []
    for x,y,right,bottom in old.BOXES:
        mask = np.zeros(old.SIZE[::-1],dtype=bool)
        mask[y:bottom,x:right] = True
        masks.append(mask)
    scorer = env["PointingEval"]()
    batch = [dict(points=old.CENTERS,masks=masks,image_size=old.SIZE)]
    prediction = dict(predictions=[np.array([1,-1])],prompts=[np.array([0])])
    decoder = Decoder()
    original,rows,counts = sweep()
    checked = 0
    for row in [original,*rows]:
        for seq in permutations(row["points"]):
            decoder.text = old.tags([(x/2,y) for x,y in seq])
            decoded = env["extract_points"](decoder.text,*old.SIZE)
            np.testing.assert_allclose(decoded,seq,rtol=0,atol=1e-12)
            got = scorer(batch,prediction,decoder)
            assert all(isclose(got[k],row[k],abs_tol=1e-9) for k in ("precision","recall","f1"))
            checked += 1
    assert checked==608 and counts=={1:8,2:69,3:24}
    assert [r["percent"] for r in rows if r["tied"]>1]==[31]
    assert [r["percent"] for r in rows if len(r["hits"])<r["most_hits"]]==list(range(8))
    assert original["cost"]==22 and rows[7]["cost"]==96 and rows[7]["most_hits"]==2
    return dict(commit=manifest["repo_revision"],sources=sources,
                reader=sha256((ROOT/"labs/194-card-points/move_point.py").read_bytes()).hexdigest(),
                total=checked,original=original,counts=counts,
                samples=[rows[x] for x in (0,7,8,31,32,53,54,77,78,100)],
                all_hits=[len(r["hits"]) for r in rows],
                scope="Integer horizontal percentages. All index permutations, including duplicates. Fixed decoder text, PNG and rectangle masks. No inference.")


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable Python assertions")
    report = run()
    Path(__file__).with_suffix(".json").write_bytes((json.dumps(report,indent=2)+"\n").encode())
    print(report["total"],report["counts"],report["samples"][1])
