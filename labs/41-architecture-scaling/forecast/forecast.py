"""Small CPU forecasts. Only predict and score import the Lab32 trainer."""
from argparse import ArgumentParser
from datetime import datetime, timezone
from hashlib import sha256
import json
import math
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
BASE = HERE.parents[1] / "32-training-upgrade"


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def save(path, data):
    path.parent.mkdir(exist_ok=True, parents=True)
    with path.open("xb") as handle:
        handle.write((json.dumps(data, indent=2, ensure_ascii=False, allow_nan=False) + "\n").encode())


def require(condition, label):
    if not condition:
        raise ValueError(label)


def identity():
    ids = {key:digest(BASE / key) for key in PLAN["inputs"]}
    require(ids == PLAN["inputs"], "Lab32 inputs differ")
    return dict(inputs=ids, plan=digest(HERE / "plan.json"), script=digest(Path(__file__)))


def fit(rows, target):
    xs = [r["step"] for r in rows]
    require(xs == PLAN["fit"] and max(xs) < target == PLAN["target"], "wrong forecast horizon")
    ys = [r["development"]["mean_nll"] for r in rows]

    def line(power):
        x = [s ** power for s in xs]
        mx, my = math.fsum(x) / len(x), math.fsum(ys) / len(ys)
        var = math.fsum((u - mx)**2 for u in x)
        cov = math.fsum((u - mx) * (v - my) for u, v in zip(x, ys, strict=True))
        a = cov / var
        c = my - a * mx
        return dict(slope=a, intercept=c, predicted=c + a * target ** power)

    return dict(inverse_sqrt=line(-0.5), inverse=line(-1), last=dict(predicted=ys[-1]))


def make_prefix(engine, pair):
    cfg = read(BASE / "configs/context32.json")
    cfg.update(seed=pair[0], shuffle_seed=pair[1], steps=PLAN["target"], eval_every=16)
    trainer = engine.Trainer(engine.Config(**cfg))
    trainer.start()
    trainer.train_until(PLAN["fit"][-1])
    return trainer


def snapshot(engine, trainer):
    cfg = trainer.config
    return dict(seeds=[cfg.seed,cfg.shuffle_seed], runtime=trainer.runtime, inputs=trainer.identity,
                initial=trainer.initial_parameter_hash, weights=engine.tensor_hash(trainer.model.state_dict()),
                history=engine.object_hash(trainer.history), evaluations=trainer.evaluations)


def predict(engine, dest):
    ids = identity()
    runs = []
    for pair in PLAN["seeds"]:
        trainer = make_prefix(engine,pair)
        row = snapshot(engine,trainer)
        forecasts = fit(row["evaluations"][1:],PLAN["target"])
        runs.append(dict(prefix=row,estimates=forecasts))
        print(pair, [round(x["predicted"],6) for x in forecasts.values()], flush=True)
    save(dest,dict(identity=ids, at=datetime.now(timezone.utc).isoformat(), runs=runs))


def check_prefix(prediction):
    require(prediction["identity"] == identity(), "forecast input or program changed")
    require([r["prefix"]["seeds"] for r in prediction["runs"]] == PLAN["seeds"], "missing seed or order")
    for row in prediction["runs"]:
        ev = row["prefix"]["evaluations"]
        require(ev[0]["step"] == 0, "missing initialization")
        guesses = fit(ev[1:],PLAN["target"])
        for key in PLAN["estimators"]:
            for name,value in guesses[key].items():
                require(math.isclose(value,row["estimates"][key][name],rel_tol=1e-12,abs_tol=1e-12),
                        "estimate changed")


def compare(row, actual):
    value = actual["evaluations"][-1]["development"]["mean_nll"]
    errors = {}
    for key in PLAN["estimators"]:
        delta = value - row["estimates"][key]["predicted"]
        errors[key] = dict(signed=delta,absolute=abs(delta))
    return errors


def aggregate(runs):
    return {k:math.fsum(r["errors"][k]["absolute"] for r in runs)/len(runs)
            for k in PLAN["estimators"]}


def score(engine, src, dest):
    pred = read(src)
    check_prefix(pred)
    # Recreate and verify every prefix before continuing ANY of the five runs.
    states = []
    for row in pred["runs"]:
        trainer = make_prefix(engine,row["prefix"]["seeds"])
        require(snapshot(engine,trainer) == row["prefix"], "CPU prefix mismatch; use a fresh prediction folder")
        states.append(trainer.checkpoint())
    runs = []
    for state,row in zip(states,pred["runs"],strict=True):
        trainer = engine.Trainer.restore(state)
        require(snapshot(engine,trainer) == row["prefix"], "restore mismatch")
        trainer.train_until(PLAN["target"])
        end = snapshot(engine,trainer)
        errors = compare(row,end)
        runs.append(dict(final=end,errors=errors))
        print(end["seeds"],end["evaluations"][-1]["development"]["mean_nll"],flush=True)
    save(dest,dict(prediction_sha256=digest(src),at=datetime.now(timezone.utc).isoformat(),
                   runs=runs,mae=aggregate(runs)))


def verify(src,dest):
    pred, obs = read(src), read(dest)
    check_prefix(pred)
    require(obs["prediction_sha256"] == digest(src), "wrong prediction file")
    for row,result in zip(pred["runs"],obs["runs"],strict=True):
        before,end = row["prefix"],result["final"]
        for key in ("seeds","runtime","initial","inputs"):
            require(before[key] == end[key], key)
        require(end["evaluations"][:len(before["evaluations"])] == before["evaluations"], "prefix lost")
        require([r["step"] for r in end["evaluations"]] == list(range(0,129,16)), "schedule")
        for r in end["evaluations"]:
            v = r["development"]
            require(v["targets"] == 392 and v["mean_nll"] == v["nll_sum"]/392, "denominator")
        require(compare(row,end) == result["errors"],"incorrect error")
    require(aggregate(obs["runs"]) == obs["mae"], "incorrect MAE")
    print(json.dumps(obs["mae"],indent=2))


PLAN = read(HERE / "plan.json")

if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("action",choices=("predict","score","check"))
    parser.add_argument("directory",type=Path)
    args = parser.parse_args()
    src, dest = args.directory/"predicted.json", args.directory/"observed.json"
    if args.action == "check":
        verify(src,dest)
    else:
        identity()
        require(not (src if args.action == "predict" else dest).exists(), "use a new directory")
        sys.path.insert(0,str(BASE))
        import training_upgrade as engine
        require(Path(engine.__file__).resolve() == BASE / "training_upgrade.py", "wrong trainer")
        if args.action == "predict":
            predict(engine,src)
        else:
            score(engine,src,dest)
            verify(src,dest)
