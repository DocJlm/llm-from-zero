"""Frozen modular arithmetic task. No model libraries or external data required."""
from collections import Counter
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
from random import Random

HERE = Path(__file__).resolve().parent
K_VALUES = (0, 1, 2, 4)
SEEDS = (11, 23, 37, 53, 71)
BATCH = 16
STEPS = 2000
MODES = (("clean", 0), ("clean", 1), ("clean", 2), ("clean", 4),
         ("reverse", 2), ("reverse", 4), ("rotate_y", 2), ("rotate_y", 4))


def encoded(obj):
    return (json.dumps(obj, separators=(",", ":"), allow_nan=False, sort_keys=True)+"\n").encode()


def digest(data):
    return sha256(data).hexdigest()


def solve(pairs, query):
    """Interpolate using the first two distinct x values. No claim for noisy examples."""
    (x1, y1), (x2, y2) = pairs[:2]
    return (y1 + (query-x1) * (y2-y1) * pow(x2-x1, -1, 7)) % 7


def plan():
    rng = Random(2020)
    tasks = [list(t) for t in product(range(1, 7), range(7))]
    rng.shuffle(tasks)
    prompts = [rng.sample([x for x in range(7) if x != q], 4) for q in range(7)]
    return dict(version=1, train=tasks[:30], validation=tasks[30:36], test=tasks[36:],
                support_by_query=prompts, split_seed=2020, order_seed=2021, seeds=list(SEEDS),
                modes=[list(m) for m in MODES], steps=STEPS, batch=BATCH,
                model=dict(context=128, depth=2, heads=4, width=64, ff=256, tokens=14,
                           answers=7, dropout=0, dtype="float32", norm="pre", activation="GELU"),
                adam=dict(lr=0.0003, betas=[0.9, 0.95], eps=1e-8, weight_decay=0.0),
                selection="last step, all seeds, no validation or test feedback")


def example(task, q, support, mode="clean"):
    a, b = task
    xs = list(support)
    if not (1 <= a <= 6 and 0 <= b < 7 and 0 <= q < 7 and len(xs) in K_VALUES
            and all(0 <= x < 7 for x in xs) and len(set(xs+[q])) == len(xs)+1):
        raise ValueError("Invalid task, query, or demonstrations")
    ys = [(a*x+b) % 7 for x in xs]
    if mode == "reverse" and len(xs) >= 2:
        xs.reverse()
        ys.reverse()
    elif mode == "rotate_y" and len(xs) >= 2:
        ys = ys[1:] + ys[:1]
    elif mode != "clean":
        raise ValueError("Use at least two pairs for each control")
    ids = [i for x, y in zip(xs, ys, strict=True) for i in (x, 7+y)] + [q]
    return ids, (a*q+b) % 7


def schedule(spec):
    rng = Random(spec["order_seed"])
    order = []
    for _ in range(spec["steps"] // 4):
        for k in rng.sample(K_VALUES, 4):
            batch = []
            for _ in range(spec["batch"]):
                task = rng.randrange(len(spec["train"]))
                q = rng.randrange(7)
                pool = [x for x in range(7) if x != q]
                held = set(spec["support_by_query"][q][:k])
                xs = rng.sample(pool,k)
                while k and set(xs) == held:
                    xs = rng.sample(pool,k)
                batch.append([task,q,xs])
            order.append(batch)
    return order


def evaluation(spec, mode, k):
    for split in ("train", "validation", "test"):
        for a,b in spec[split]:
            for q,xs in enumerate(spec["support_by_query"]):
                ids, y = example((a,b), q, xs[:k], mode)
                yield [split,a,b,q,ids,y]


def freeze(folder):
    spec = plan()
    order = schedule(spec)
    histogram = Counter(example(spec["train"][t],q,xs)[1] for batch in order for t,q,xs in batch)
    spec["train_label_histogram"] = [histogram[i] for i in range(7)]
    spec["order_sha256"] = digest(encoded(order))
    spec["evaluation_sha256"] = digest(encoded([list(evaluation(spec,*m)) for m in MODES]))
    folder.mkdir(exist_ok=False,parents=True)
    (folder/"order.json").write_bytes(encoded(order))
    (folder/"plan.json").write_bytes((json.dumps(spec,indent=2)+"\n").encode())


def inputs(folder):
    spec = json.loads((folder/"plan.json").read_bytes())
    base = plan()
    if any(spec[key] != value for key,value in base.items()):
        raise ValueError("Plan does not match protocol")
    raw = (folder/"order.json").read_bytes()
    if digest(raw) != spec["order_sha256"] or raw != encoded(schedule(spec)):
        raise ValueError("Training order mismatch")
    order = json.loads(raw)
    hist = Counter(example(spec["train"][t],q,xs)[1] for batch in order for t,q,xs in batch)
    if spec["train_label_histogram"] != [hist[i] for i in range(7)]:
        raise ValueError("Training label counts mismatch")
    if spec["evaluation_sha256"] != digest(encoded([list(evaluation(spec,*m)) for m in MODES])):
        raise ValueError("Evaluation prompts mismatch")
    return spec, order


if __name__ == "__main__":
    freeze(HERE/"frozen")
    print(inputs(HERE/"frozen")[0]["order_sha256"])
