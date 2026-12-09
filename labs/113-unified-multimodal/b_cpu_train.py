"""One original Lab113 CPU run, or a separate 200 to 400 recovery check."""
from pathlib import Path
from time import perf_counter
from types import SimpleNamespace
import argparse
import traceback

import b_cpu_preflight as pre
import b_unified_experiment_v1 as b
import data_eval_v1 as d


def run(root, name, recovery=False):
    cfg, scenes, requests, jobs = pre.inputs()
    profile = pre.profile(jobs[name])
    probe = pre.read(root/'preflight.json')
    pre.check(probe['protocol'] == b.protocol(cfg) and probe['probe_sha256'] == b.sha(pre.__file__)
              and probe['jobs_sha256'] == b.sha(pre.PLAN/'jobs.jsonl'), 'preflight mismatch')
    out = root/('recovery' if recovery else 'training')/name
    parent = (root/'training'/name/'step-000200.pt').as_posix() if recovery else None
    args = SimpleNamespace(**profile, updates=400 if recovery else 2000, resume=parent)
    out.mkdir(parents=True, exist_ok=False)
    try:
        meta = dict(job=name, utc_start=pre.now(), preflight_sha256=b.sha(root/'preflight.json'),
                    runner_sha256=b.sha(__file__), memory_before=pre.memory(), threads=b.torch.get_num_threads())
        started = perf_counter()
        b.train(args, cfg, scenes, requests, out)
        meta.update(seconds_in_train=perf_counter()-started, utc_end=pre.now(), memory_after=pre.memory())
        meta['files'] = {p.name: b.sha(p) for p in sorted(out.iterdir())}
        if recovery:
            meta['parent_sha256'] = b.sha(parent)
        d.dump(out/'receipt.json', meta)
        print(name, meta['seconds_in_train'], flush=True)
    except Exception:
        d.dump(out/'failure.json', dict(utc=pre.now(), error=traceback.format_exc()))
        raise


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('root', type=Path)
    p.add_argument('job')
    p.add_argument('--recovery', action='store_true')
    a = p.parse_args()
    run(a.root, a.job, a.recovery)
