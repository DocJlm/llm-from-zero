"""A two-revision toy index. Enumerate interruptions, retry duplication, and reordering."""
from itertools import product
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def transition(revision, stage, old, new, log):
    # A stage is how far this attempt gets. The source and log update are one abstract action.
    if stage >= 1:
        old.append(revision)
        log.append(revision)
    if stage >= 2:
        new.append(revision)


def compare(stages):
    old,new,log = [],[],[]
    for revision,stage in enumerate(stages,1):
        transition(revision,stage,old,new,log)
    copied = new.copy()
    for revision in log:
        copied.append(revision)
    return dict(stages=stages,source=old,index=new,blind_replay=copied,by_id=sorted(set(copied)))


def main():
    cases = [compare(stages) for stages in product(range(3),repeat=2)]
    assert len(cases)==9 and sum(c["source"]!=c["index"] for c in cases)==5
    assert sum(c["source"]!=c["blind_replay"] for c in cases)==5
    assert all(c["source"]==c["by_id"] for c in cases)
    stale = next(c for c in cases if c["stages"]==(1,2))
    assert stale["source"]==[1,2] and stale["index"]==[2] and max(stale["source"])==max(stale["index"])
    deliveries = [[1,2],[2,1],[1,2,1],[2,2,1]]
    outcomes=[]
    for ids in deliveries:
        dedup = list(dict.fromkeys(ids))
        outcomes.append(dict(delivery=ids,last=ids[-1],deduplicated_last=dedup[-1],largest_revision=max(ids)))
    assert sum(c["deduplicated_last"]!=2 for c in outcomes)==2
    result=dict(scope="In-memory transitions only. Two unique monotone revision IDs, one source, no deletes. "
                      "Stages 0,1,2 stop before both writes, after source+log, or after both. "
                      "Replay assumes reliable eventual delivery of the whole source log. Cases are not probabilities.",
                interruption_cases=cases,delivery_cases=outcomes)
    (HERE/"easy-vibe-migration-probe-20261209.json").write_bytes((json.dumps(result,indent=2)+"\n").encode())
    print(len(cases),len(outcomes))


if __name__=="__main__":
    main()
