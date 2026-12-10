"""Check the frozen answers or a fresh generation directory against original pixels and model records."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
READING = ROOT / "research/reading"


def read(file):
    return json.loads(file.read_bytes())


def count_cards(image, color):
    # Only the original flat-color rectangles are counted, before resizing.
    pixels = image.load()
    remaining = {(x, y) for y in range(image.height) for x in range(image.width) if pixels[x, y] == color}
    count = 0
    while remaining:
        count += 1
        stack = [remaining.pop()]
        while stack:
            x, y = stack.pop()
            for p in ((x+1,y), (x-1,y), (x,y+1), (x,y-1)):
                if p in remaining:
                    remaining.remove(p)
                    stack.append(p)
    return count


def verify(run=None):
    plan_file = READING / "smolvlm-cards-plan-20261210.json"
    plan = read(plan_file)
    frozen = read(READING / "smolvlm-cards-20261210.json")
    record = read(run/"answers.json") if run else frozen
    images = run if run else HERE/"images"
    assert record["plan"] == sha256(plan_file.read_bytes()).hexdigest()
    assert record["model_manifest"] == sha256((ROOT/plan["model_manifest"]).read_bytes()).hexdigest()
    expected_pixels = read(HERE/"pixels.json")
    assert set(expected_pixels) == {p.name for p in images.glob("*.png")}
    for name, meta in expected_pixels.items():
        with Image.open(images/name) as image:
            assert image.mode=="RGB" and list(image.size)==meta["size"],name
            assert sha256(image.tobytes()).hexdigest()==meta["rgb_sha256"],name
    scene=read(ROOT/plan["scene"])
    rows={(r["case"],r["mode"]):r for r in record["rows"]}
    assert len(rows)==len(record["rows"])==len(plan["cases"])*len(plan["modes"])
    scores={}
    for i,case in enumerate(plan["cases"]):
        with Image.open(images/f"case-{i}.png") as image:
            assert sha256(image.tobytes()).hexdigest()==case["rgb_sha256"]
            target=count_cards(image,tuple(scene["card"]))
            assert target==case["reference"]
        for mode in plan["modes"]:
            row=rows[i,mode["name"]]
            before,after=row["connector"]["before"],row["connector"]["after"]
            assert before[0]==after[0]==row["pixels"][1]
            assert before[1:]==[1024,768] and after[1:]==[64,576]
            assert len(list(images.glob(f"case-{i}-{mode['name']}-*.png")))==after[0]
            assert row["input_ids"].count(49190)==row["image_tokens"]==after[0]*after[1]
            assert len(row["input_ids"])==row["input_length"] and row["reference"]==target
            assert row["rgb"]==case["rgb_sha256"] and row["eos"] and row["new_tokens"][-1]==49279
            hit=row["answer"]==str(target)
            assert hit==row["exact"]
            scores[mode["name"]]=scores.get(mode["name"],0)+int(hit)
    return dict(cases=len(plan["cases"]),runs=len(rows),images=len(expected_pixels),correct=scores,
                same_rows_as_frozen=record["rows"]==frozen["rows"])


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Run with Python assertions enabled")
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run",type=Path,help="Fresh directory written by the generation program")
    print(json.dumps(verify(parser.parse_args().run),ensure_ascii=False,indent=2))
