"""Check all model/split/task pairings against the original V2 report and deterministic controls."""
from copy import deepcopy
import json
from itertools import product
from pathlib import Path
import subprocess
import sys
from zipfile import ZipFile
from part17_reader_zip import ROOT, digest, write

LAB = ROOT/"labs/122-capability-project"
ARCHIVE = ROOT/"docs/public/labs/122-capability-project/capability-project-v2.zip"
sys.path.insert(0,str(LAB))
import pair_answers as pairs


def run():
    assert digest(ARCHIVE) == pairs.ARCHIVE
    with ZipFile(ARCHIVE) as z:
        def read(name):
            return z.read(pairs.ROOT+name)
        def rows(name):
            return [json.loads(row) for row in read(name).splitlines()]
        report = json.loads(read("generation-stage-v1/scored/report.json"))
        q = rows("data-stage-v1/prepared/cpu-old-train.jsonl")
        a,b = [rows("generation-stage-v1/scored/"+n+"/cpu-old-train.jsonl") for n in ("base","lora-17081")]
    cases = []
    for model,split,task in product(pairs.MODELS,pairs.SPLITS,["copy","lookup"]):
        result = pairs.compare(ARCHIVE,model,split,task)
        row = report["old_task_retention"][model]["cpu-old-"+split][task]
        one = result["question"]
        assert one["n"] == row["n"] and one["before"] == row["base_correct"]
        assert one["retention"] == row["retained_among_base_correct"]
        assert all(len(one[k]) == row[k] for k in ["kept","lost","gained","neither"])
        assert one["n"] == (24 if split=="train" else 8)
        for unit in ["question","at_least_one","both"]:
            data = result[unit]
            assert data["n"] == one["n"] // (1 if unit == "question" else 2)
            assert len(data["kept"])+len(data["lost"]) == data["before"]
            assert len(data["kept"])+len(data["gained"]) == data["after"]
            assert (data["before"] == 0) == (data["retention"] is None)
        cases.append(result)
    direct = cases[18]
    assert (direct["model"],direct["split"],direct["task"]) == ("lora-17081","train","copy")
    assert direct["question"]["lost"] == ["g000-copy-complete-a"]
    assert direct["question"]["gained"] == ["g011-copy-complete-a"]
    assert direct["question"]["kept"] == ["g011-copy-complete-b"]
    assert direct["at_least_one"]["lost"] == ["g000"] and direct["at_least_one"]["kept"] == ["g011"]
    assert direct["both"]["gained"] == ["g011"] and direct["both"]["retention"] is None
    for template, value in [("a",100), ("b",111)]:
        entry = direct["by_template"][template]
        for side, v in [("before",value),("after",111)]:
            row, = entry[side]
            assert row["count"] == 12 and row["stop"] == "eos"
            assert json.loads(row["text"]) == {"status":"ok","value":v}
    first = pairs.analyze(q,a,b,"copy")
    assert first == pairs.analyze(q,a,list(reversed(b)),"copy")
    controls = {}
    def refuse(key, q,a,b):
        try:
            pairs.analyze(q,a,b,"copy")
        except ValueError as exc:
            controls[key] = str(exc)
        else:
            raise RuntimeError(key)
    refuse("missing",q,a,b[:-1])
    refuse("duplicate",q,a,b+[b[-1]])
    idx = next(i for i,x in enumerate(q) if x["task"]=="copy")
    assert sorted(x["input"]["copy_value"] for x in q if x["task"]=="copy") == [
        n for n in range(100,113) if n != 103 for _ in range(2)]
    other = deepcopy(q)
    other[idx]["input"]["copy_value"] += 1
    refuse("different_value",other,a,b)
    other = deepcopy(b)
    other[idx]["prompt_ids"][0] = 0
    refuse("different_prompt",q,a,other)
    other = deepcopy(q)
    other[idx]["template"] = "b" if other[idx]["template"]=="a" else "a"
    refuse("different_template",other,a,b)
    other = deepcopy(b)
    other[idx]["score"]["correct"] = not other[idx]["score"]["correct"]
    refuse("changed_boolean",q,a,other)
    for case in (direct,cases[20],cases[-1]):
        options = [] if case == direct else ["--model",case["model"],"--split",case["split"],"--task",case["task"]]
        result = subprocess.check_output([sys.executable,"-I","-S","-B","-X","utf8",LAB/"pair_answers.py",ARCHIVE,*options])
        assert json.loads(result) == case
    return dict(source=digest(LAB/"pair_answers.py"),test=digest(Path(__file__)),cases=cases,
                reversed_order_unchanged=True,controls=controls,cli_examples=3,additional_model_calls=0)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("assertions required")
    result = run()
    print(len(result["cases"]),result["controls"])
    write(Path(__file__).with_suffix(".json"), result)
