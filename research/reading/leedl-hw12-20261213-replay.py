"""Reproduce the two evaluation loops with the same official Gym heuristic, without rendering."""
import ast
from collections import Counter
from importlib.metadata import version
from statistics import mean
import platform
import tarfile
from types import SimpleNamespace

import gym
from gym.envs.box2d.lunar_lander import heuristic
import numpy as np

from hashlib import sha256
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
UP = ROOT/".references/datawhalechina/leedl-tutorial/Homework/HW12_RL"
WORK = ROOT/".references/leedl-rl-20261213"
MAN = ROOT/"research/manifests"
FIXED = UP/"HW12-RL.ipynb"
CLASS = WORK/"class12.ipynb"


def sha(raw):
    return sha256(raw).hexdigest()


def source():
    local,public = FIXED.read_bytes(),CLASS.read_bytes()
    assert sha(local)=="bc97e618a39278edaf0703f45ab7b7a05b5b9296dbe0a099d0d2f9b1dc1ef3c8"
    assert sha(public)=="005477a2081b045b9948e020cc6377e3d23f7df8697c088c522a4b9f198cc5f8"
    return json.loads(local)["cells"],json.loads(public)["cells"]


def report(**data):
    data.update(driver=sha(Path(__file__).read_bytes()),fixed=sha(FIXED.read_bytes()),course=sha(CLASS.read_bytes()))
    raw = (json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False)+"\n").encode()
    path = MAN/(Path(__file__).stem+".json")
    if path.exists():
        assert path.read_bytes()==raw
    else:
        with path.open("xb") as f:
            f.write(raw)
    print(path.name,sha(raw))


def packages():
    archive = WORK/"gym-0.25.2.tar.gz"
    assert sha(archive.read_bytes())=="c8323f4c6f37363710b519742a0094316deddc9d8fc9e3f6deac08d6da47150c"
    deps = Path(gym.__file__).resolve().parents[1]
    assert deps==ROOT/"tmp/rl-end-20261213/deps" and gym.__version__=="0.25.2"
    checked = 0
    with tarfile.open(archive) as f:
        for row in f:
            if row.name.startswith("gym-0.25.2/gym/") and row.name.endswith(".py"):
                assert f.extractfile(row).read()==(deps/row.name.split("/",1)[1]).read_bytes()
                checked+=1
        license_hash = sha(f.extractfile("gym-0.25.2/LICENSE.md").read())
    spec = json.loads((deps.parent/"install.json").read_bytes())
    details = {}
    for item in spec["install"]:
        meta = item["metadata"]
        assert version(meta["name"])==meta["version"]
        details[meta["name"]] = dict(version=meta["version"],file=item["download_info"]["url"].split("/")[-1],
                         sha256=item["download_info"]["archive_info"]["hashes"]["sha256"])
    assert set(details)=={"numpy","Box2D","cloudpickle","gym-notices","pygame"}
    return dict(python=platform.python_version(),gym=gym.__version__,gym_tar=sha(archive.read_bytes()),
                verified_python_files=checked,gym_license=license_hash,
                lunar_lander=sha((deps/"gym/envs/box2d/lunar_lander.py").read_bytes()),dependencies=details)


SEED = 543


def fingerprint(value):
    return sha(json.dumps(value,separators=(",",":"),allow_nan=False,sort_keys=True).encode())


class Recorder:
    """Log the first done even if a caller proceeds beyond the Gym contract."""
    def __init__(self,seed_each):
        self.seed_each = seed_each
        self.env = gym.make("LunarLander-v2")
        self.env.seed(SEED)
        self.env.action_space.seed(SEED)
        self.runs = []

    def reset(self):
        if self.seed_each:
            self.env.seed(SEED+len(self.runs))
        before = self.rng()
        x = self.env.reset()
        self.runs.append(dict(rng_before=before,start=sha(x.tobytes()),steps=[]))
        return x

    def rng(self):
        return fingerprint(self.env.unwrapped.np_random.bit_generator.state)

    def render(self,**kw):
        return None

    def step(self,action):
        s,r,d,info = self.env.step(action)
        row = self.runs[-1]
        row["steps"].append([int(action),float(r),bool(d),bool(info.get("TimeLimit.truncated",False)),sha(s.tobytes())])
        if d and "rng_at_first_done" not in row:
            row["rng_at_first_done"] = self.rng()
        return s,r,d,info

    def close(self):
        self.env.close()

    def summary(self):
        result = []
        for row in self.runs:
            seq = row["steps"]
            rewards = [v[1] for v in seq]
            first = next((i+1 for i,t in enumerate(seq) if t[2]),None)
            used = first or len(seq)
            result.append(dict(start=row["start"],rng_before=row["rng_before"],rng_at_first_done=row.get("rng_at_first_done"),
                     first_done=first,length=len(seq),after_done=len(seq)-used,valid_prefix_sum=sum(rewards[:used]),
                     after_done_counts=dict(sorted(Counter(str(r) for r in rewards[used:]).items())),
                     collected=sum(rewards),prefix_trace=fingerprint(seq[:used]),full_trace=fingerprint(seq),
                     action_sha256=sha(bytes(t[0] for t in seq))))
        return result


class Agent:
    """Replace the policy only, not Gym's observations, transitions or rewards."""
    def __init__(self,env):
        self.env = env
        self.network = SimpleNamespace(eval=lambda:None)

    def policy(self,s):
        return int(heuristic(self.env.env,s))

    def sample(self,s):
        return self.policy(s),None


def original(cells,i,body):
    nodes = ast.parse("".join(cells[i]["source"])).body
    return compile(ast.Module(body=body(nodes),type_ignores=[]),f"cell{i}","exec")


def call(mode,seed_each,actions=None,cap=None):
    env = Recorder(seed_each)
    agent = Agent(env)
    stub = lambda *args,**kw:None
    screen = SimpleNamespace(gcf=stub,imshow=lambda *_:SimpleNamespace(set_data=stub),display=stub,clear_output=stub)
    ctx = dict(agent=agent,env=env,np=np,plt=screen,display=screen,action_list=actions,print=stub)
    try:
        if mode=="fixed":
            exec(original(C,25,lambda nodes:nodes),ctx)
            rewards,actions = ctx["test_agent"](agent,env,max_steps=cap,plot_flag=False)
        elif mode=="limit":
            rewards,actions = [],[]
            for _ in range(5):
                s = env.reset()
                total,episode = 0.,[]
                for _ in range(cap):
                    a = agent.policy(s)
                    episode.append(a)
                    s,r,d,_ = env.step(a)
                    total+=r
                    if d:
                        break
                actions.append(episode)
                rewards.append(total)
        elif mode=="class":
            # Skip fix(env,seed). The recorder seeds Gym once and the heuristic needs no network RNG.
            exec(original(P,38,lambda nodes:nodes[1:]),ctx)
            rewards,actions = ctx["test_total_reward"],ctx["action_list"]
        else:
            # Replay the original loop only. No file loading, shell commands or deserialization.
            cells,i = (C,32) if mode=="replay-fixed" else (P,49)
            ctx["test_total_reward"] = []
            def just_for(nodes):
                loop, = [v for v in nodes if isinstance(v,ast.For)]
                return [loop]
            exec(original(cells,i,just_for),ctx)
            rewards = ctx["test_total_reward"]
        rows = env.summary()
        assert len(rows)==len(rewards)==len(actions)==5
        # Python 3.12 sum compensates roundoff. The notebooks instead accumulate one reward per step.
        for row,reward in zip(rows,rewards,strict=True):
            assert abs(row["collected"]-reward)<1e-9
            row["collected"] = float(reward)
        return actions,dict(rows=rows,mean=mean(map(float,rewards)))
    finally:
        env.close()


def compare(mode,seed_each,cap):
    actions,data = call(mode,seed_each,cap=cap)
    _,replay = call("replay-fixed",seed_each,actions)
    assert replay==call("replay-class",seed_each,actions)[1]
    comparisons = []
    for x,y in zip(data["rows"],replay["rows"],strict=True):
        comparisons.append(dict(same_start=x["start"]==y["start"],same_rng=x["rng_before"]==y["rng_before"],
              same_valid_prefix=x["prefix_trace"]==y["full_trace"],exact_end=y["first_done"]==x["length"]))
    return dict(mode=mode,cap=cap,seed_each=seed_each,collected=data,replayed=replay,paired=comparisons)

def main():
    pkg = packages()
    regular = compare("class",False,None)
    assert regular["collected"]==regular["replayed"]
    assert all(all(r.values()) for r in regular["paired"])
    assert call("fixed",False)[1]==regular["collected"]
    kinds = [regular]
    for seed_each in (False,True):
        for cap in (200,300):
            trial = compare("fixed",seed_each,cap)
            limited = compare("limit",seed_each,cap)
            assert limited["collected"]==limited["replayed"]
            assert all(r["after_done"]==0 and r["length"]<=cap for r in limited["collected"]["rows"])
            assert all(r["length"]==cap+1 for r in trial["collected"]["rows"])
            assert all(r["same_start"]==r["same_rng"] for r in trial["paired"])
            if seed_each:
                assert all(r["same_valid_prefix"] for r in trial["paired"])
            else:
                assert [p["same_start"] for p in trial["paired"]]==[True,False,False,False,False]
            if cap==300 and not seed_each:
                first = trial["collected"]["rows"][0]
                assert first["first_done"]==177 and first["after_done_counts"]=={"100.0":124}
                assert all(r["after_done_counts"]=={"100.0":r["after_done"]} for r in trial["collected"]["rows"])
                assert regular["collected"]==limited["collected"]
            kinds.extend([trial,limited])
    for r in kinds:
        print(r["mode"],r["cap"],r["seed_each"],round(r["collected"]["mean"],6),
              round(r["replayed"]["mean"],6),[q["first_done"] for q in r["collected"]["rows"]])
    report(packages=pkg,cases=kinds,seed=SEED,
           scope="Original evaluation and replay loops with the Gym heuristic. Calls after done are invalid probes, never performance measurements. No trained weights.")


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    C,P = source()
    main()
