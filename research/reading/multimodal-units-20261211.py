"""Independent regrouping of three public reader archives. No weights are loaded."""
from collections import Counter, defaultdict
from hashlib import sha256
from itertools import combinations, product
import json
from pathlib import Path
import re
import sys
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[2]
LOCK = {
    "video-motion": "3d196920e1b94825a2dc55cc61b17e94543432bfa76f13869edb6706c837ecb7",
    "unified-results": "1485336f3dabc83c81ab26564281d780622585eb4d375635f6cdb14fbc867a22",
    "evidence-transcripts": "dd1fcb0a1ee338adde7f5e9e1ade49367f9f928a2b51ce94882aad4c2be1f3ad"
}


def frames(get):
    folder = "docs/public/labs/video-motion/"
    index = json.loads(get(folder + "index.json"))
    assert index["group"] == "x24_y40_teal"
    clips = index["clips"]
    assert len(clips) == 144
    totals = {}
    for arch in ["independent", "coupled"]:
        causes = Counter()
        areas = []
        prefix = set()
        for name, row in clips.items():
            if not name.startswith(arch + "-"):
                continue
            rgb = get(folder + name + ".rgb")
            assert len(rgb) == 9 * 12288 and sha256(rgb).hexdigest() == row["sha256"]
            prefix.add(sha256(rgb[:12288]).hexdigest())
            assert len(row["frames"]) == 8
            for j, record in enumerate(row["frames"], 1):
                raw = rgb[12288*j:12288*(j+1)]
                xy = [divmod(k,64) for k,(r,g,b) in enumerate(zip(raw[::3],raw[1::3],raw[2::3]))
                      if 8 <= r <= 56 and 136 <= g <= 184 and 104 <= b <= 152]
                assert len(xy) == record["area"]
                areas.append(len(xy))
                if not xy:
                    cause = "empty"
                    assert record["box"] is None
                else:
                    yy,xx = zip(*xy)
                    assert record["box"] == [min(xx),min(yy),max(xx)+1,max(yy)+1]
                    fails = [label for label,bad in [
                        ("area", not 30 <= len(xy) <= 90),
                        ("width", not 5 <= max(xx)-min(xx) <= 9),
                        ("height", not 5 <= max(yy)-min(yy) <= 9)] if bad]
                    cause = "+".join(fails) if fails else "valid"
                assert (cause=="valid") == record["valid"]
                causes[cause] += 1
        assert len(prefix) == 1 and sum(causes.values()) == 576 and not causes["valid"]
        assert prefix.pop() in {sha256(get(folder+n+".rgb")[:12288]).hexdigest() for n in index["targets"]}
        totals[arch] = dict(future=sum(causes.values()), area_range=[min(areas),max(areas)],
                            below=sum(a<30 for a in areas), above=sum(a>90 for a in areas),
                            by_reason=dict(sorted(causes.items())),
                            eligible=causes["valid"], conditional_mae=None)
    return totals


def questions(get):
    root = "research/first-edition-review/part16-lab113/"
    requests = [json.loads(s) for s in get("labs/113-unified-multimodal/results/data-v1/requests.jsonl").splitlines()]
    qs = [r for r in requests if r["split"]=="test" and r["task"]=="Q"]
    truth = {r["request_id"]:r["target"]["answer"] for r in qs}
    attrs = ["color","brightness","position","pattern"]
    groups = defaultdict(dict)
    for r in qs:
        groups[r["input"]["image_scene_id"]][r["attribute"]] = r["request_id"]
    assert len(qs) == len(truth) == 384 and len(groups) == 96
    assert all(set(g)==set(attrs) for g in groups.values())
    grid = Counter(tuple(truth[items[k]] for k in attrs) for items in groups.values())
    levels = [sorted(set(col)) for col in zip(*grid)]
    assert list(map(len,levels))==[3,2,4,2] and all(grid[item]==2 for item in product(*levels))
    assert all(set(a).isdisjoint(b) for a,b in combinations(levels,2))
    # Coefficient of x^j counts images with j mistakes for one constant answer tuple.
    coefficients = [2]
    for choices in levels:
        extra = [0]+[v*(len(choices)-1) for v in coefficients]
        coefficients = [a+b for a,b in zip(coefficients+[0],extra)]
    assert coefficients==[2,14,34,34,12]
    jobs = sorted(json.loads(get(root+"selection.json"))["jobs"])
    assert len(jobs) == 12
    report = {}
    for mode in ["full","no_image","no_text"]:
        batches = {}
        right = {}
        for job in jobs:
            data = root+"test/"+job+"/"+mode+"/"
            raw = get(data+"predictions.jsonl")
            assert sha256(raw).hexdigest() == json.loads(get(data+"sample.json"))["predictions_sha256"]
            pred = [json.loads(s) for s in raw.splitlines()]
            subset = [p for p in pred if p["request_id"] in truth]
            answers = {p["request_id"]:p["answer"] for p in subset if p["status"]=="ok"}
            assert len(pred)==672 and len(subset)==384 and answers.keys()==truth.keys()
            right[job] = {i for i,v in answers.items() if v == truth[i]}
            flags = [r for r in json.loads(get(data+"metrics.json"))["rows"] if r["task"]=="Q"]
            assert len(flags)==384 and {r["request_id"] for r in flags}==truth.keys()
            assert {r["request_id"] for r in flags if r["success"]} == right[job]
            errors = {s:sum(i not in right[job] for i in g.values()) for s,g in groups.items()}
            hist = [list(errors.values()).count(i) for i in range(5)]
            assert sum(hist)==96 and sum(i*c for i,c in enumerate(hist))==384-len(right[job])
            rec = dict(by_error_count=hist, wrong=384-len(right[job]), affected=96-hist[0])
            if mode=="no_image":
                choices = [set(answers[g[k]] for g in groups.values()) for k in attrs]
                assert all(len(c)==1 and c.issubset(v) for c,v in zip(choices,levels))
                rec["constant_tuple"] = [next(iter(c)) for c in choices]
                rec["perfect"] = sorted(s for s,e in errors.items() if e==0)
                assert rec["wrong"]==232 and rec["affected"]==94 and hist==coefficients
            if mode=="no_text":
                assert all(len({answers[i] for i in g.values()})==1 for g in groups.values())
                assert rec["affected"]==96 and not any(hist[:3])
            batches[job] = rec
        reversals = sum((l["wrong"]-r["wrong"])*(l["affected"]-r["affected"])<0
                        for l,r in combinations(batches.values(),2))
        report[mode] = dict(jobs=batches, strict_reversals_in_66_pairs=reversals)
        if mode=="no_image":
            intersections = Counter(len(set(a["perfect"]) & set(b["perfect"]))
                                    for a,b in combinations(batches.values(),2))
            report[mode]["perfect_set_overlap"] = dict(sorted(intersections.items()))
            report[mode]["distinct_tuples"] = len({tuple(a["constant_tuple"]) for a in batches.values()})
            a,b = (right["shared-full-seed"+s] for s in ("11","29"))
            report[mode]["same_questions_11_29"] = dict(both=len(a&b), only11=len(a-b), only29=len(b-a),
                                                      neither=len(truth)-len(a|b))
            assert sum(intersections.values())==66
    return report

def quotes(get):
    data = json.loads(get("docs/.vitepress/theme/data/evidence-asr.json"))
    scripts = json.loads((ROOT/"labs/114-multimodal-evidence/material-b-v1/speech-scripts.json").read_bytes())
    lines = {item["id"]:item["intended_text"] for item in scripts["items"]}
    out = {}
    for key, script, tokens in [("B5","speech-main",["6除以9","6除以90億","6除以九"]),
                                ("B6","speech-correction",["6改為期","6改為七"])]:
        raw = get("research/first-edition-review/part16-lab114-speech/"+key+"-response.json")
        record = data[key]
        assert sha256(raw).hexdigest()==record["response_sha256"] and record["reference"]==lines[script]
        s = json.loads(raw)["text"]
        assert s==record["transcript"] and record["word_times"] is None
        checks = []
        for q in tokens:
            spans = [list(m.span()) for m in re.finditer(re.escape(q),s)]
            checks.append(dict(quote=q,spans=spans,following=[s[b:b+3] for a,b in spans]))
        out[key] = checks
    assert out["B5"][0]["spans"]==[[23,27]] and out["B5"][0]["following"][0].startswith("0億")
    assert out["B6"][0]["spans"]==[[3,7]] and not out["B6"][1]["spans"]
    return out


def audit():
    out = dict(program=sha256(Path(__file__).read_bytes()).hexdigest(), archives=LOCK)
    for name,fn in zip(LOCK, [frames,questions,quotes]):
        path = ROOT/"docs/public/labs"/name/(name+".zip")
        assert sha256(path.read_bytes()).hexdigest()==LOCK[name]
        with ZipFile(path) as archive:
            assert len(archive.namelist()) == len(set(archive.namelist()))
            out[name] = fn(lambda member: archive.read(name+"/"+member))
    return (json.dumps(out,ensure_ascii=False,indent=2)+"\n").encode()


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    data=audit()
    receipt=Path(__file__).with_suffix(".json")
    if sys.argv[1:]==["--write"]:
        receipt.write_bytes(data)
    else:
        assert not sys.argv[1:] and data==receipt.read_bytes()
    print(sha256(data).hexdigest())
