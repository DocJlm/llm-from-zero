"""Six checks, one final answer. Trace the precedence constraint and the real queue separately."""
from __future__ import annotations

import argparse
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
from itertools import permutations
import json
from pathlib import Path
from threading import Barrier, get_ident
from time import perf_counter_ns

DEPENDENCIES = {'A': '', 'B': 'A', 'C': 'A', 'D': 'A', 'E': 'C', 'F': 'BDE'}
POLICIES = ('BCED', 'BDCE', 'BCDE')
REFERENCE = Path(__file__).with_name('reference.json')


def costs(recheck: int) -> dict[str, int]:
    if type(recheck) is not int or not 1 <= recheck <= 9:
        raise ValueError('复算用时必须是 1 至 9 的整数')
    return dict(A=2, B=6, C=4, D=3, E=recheck, F=2)


def validate(slots: int, priority: str) -> None:
    if type(slots) is not int or not 1 <= slots <= 10:
        raise ValueError('工位数必须是 1 至 10 的整数')
    if not isinstance(priority, str) or sorted(priority) != list('BCDE'):
        raise ValueError('优先级必须恰好包含 B、C、D、E 各一次')


def ready(order: str, todo: set[str], completed: set[str]) -> list[str]:
    return [n for n in order if n in todo and set(DEPENDENCIES[n]) <= completed]


def schedule(slots: int, priority: str, recheck: int = 5) -> dict:
    """Discrete event simulation. Complete every simultaneous finish before dispatching."""
    validate(slots, priority)
    duration = costs(recheck)
    todo = set(duration)
    completed = set()
    plan = {}
    now = 0
    while todo:
        busy = {slot for slot, _, end in plan.values() if end > now}
        free = [i for i in range(1, slots+1) if i not in busy]
        for task, slot in zip(ready('A'+priority+'F', todo, completed), free):
            todo.remove(task)
            plan[task] = [slot, now, now + duration[task]]
        now = min(end for _, _, end in plan.values() if end > now)
        completed.update(n for n, (_, _, end) in plan.items() if end <= now)
    span = 2 + max(6, 4 + recheck, 3) + 2
    work = sum(duration.values())
    return dict(slots=slots, priority=priority, recheck=recheck, work=work, span=span,
                lower=max(span, (work+slots-1)//slots), finish=plan['F'][2], plan=plan)


def best(slots: int, recheck: int = 5) -> int:
    """Exact for this graph. Enumerate ordered queues, even queues that wait for a dependency."""
    validate(slots, 'BCDE')
    duration = costs(recheck)
    candidates = []
    # Assigning jobs to worker queues fixes one predecessor inside each queue.
    # A and F must be alone at the ends, so only B, C, D, E need placements.
    for order in permutations('BCDE'):
        for cuts in range(8):
            if cuts.bit_count() >= slots:
                continue
            prereq = {n: set(DEPENDENCIES[n]) for n in order}
            for i in range(3):
                if not cuts & (1 << i):
                    prereq[order[i+1]].add(order[i])
            times = {'A': duration['A']}
            while prereq:
                batch = [n for n, needs in prereq.items() if needs <= times.keys()]
                if not batch:
                    break  # a queue puts E before C on the same worker
                for n in batch:
                    times[n] = duration[n] + max(times[q] for q in prereq.pop(n))
            if not prereq:
                candidates.append(max(times.values()) + duration['F'])
    return min(candidates)


def reference() -> list:
    rows = []
    for slots in (1, 2, 3, 10):
        for recheck in range(1, 10):
            optimum = best(slots, recheck)
            for policy in POLICIES:
                row = schedule(slots, policy, recheck)
                rows.append([slots, recheck, policy, row['work'], row['span'], row['lower'],
                             optimum, row['finish'], [row['plan'][n] for n in 'ABCDEF']])
    return rows


def execute(slots: int, priority: str, fail: bool = False) -> dict:
    """Actually perform the checks with local threads. No artificial sleep or model requests."""
    validate(slots, priority)
    barrier = Barrier(2, timeout=15) if slots >= 2 else None
    # Fixed input, deliberately independent of the simulated durations.
    source = {'sheet': '校对表 v1', 'values': [2, 4, 5], 'caption': '件数', 'reported': 11}
    gate = set([n for n in priority if n in 'BCD'][:2])
    start = perf_counter_ns()

    def check(name, inputs):
        begin = perf_counter_ns() - start
        if barrier and name in gate:
            barrier.wait()  # only the first two parallel jobs, as a concurrency witness
        if name == 'A':
            value = source.copy()
        elif name == 'B':
            value = inputs['A']['sheet']
        elif name == 'C':
            if fail:
                return None, [get_ident(), begin, perf_counter_ns()-start, 'missing']
            value = tuple(inputs['A']['values']), inputs['A']['reported']
        elif name == 'D':
            value = inputs['A']['caption']
        elif name == 'E':
            values, expected = inputs['C']
            if sum(values) != expected:
                raise ValueError('合计不符')
            value = expected
        else:
            value = f"{inputs['B']}，{inputs['D']}合计 {inputs['E']}"
        return value, [get_ident(), begin, perf_counter_ns()-start, 'ok']

    values, events, running = {}, {}, {}
    todo = set(DEPENDENCIES)
    with ThreadPoolExecutor(max_workers=slots) as pool:
        while todo or running:
            choices = ready('A'+priority+'F', todo, set(values))
            for name in choices[:slots-len(running)]:
                inputs = {p: values[p] for p in DEPENDENCIES[name]}
                running[pool.submit(check, name, inputs)] = name
                todo.remove(name)
            if not running:
                break
            done, _ = wait(running, return_when=FIRST_COMPLETED)
            for future in done:
                name = running.pop(future)
                value, events[name] = future.result()
                if value is not None:
                    values[name] = value
    # Keep only local worker labels. Raw thread IDs are not useful outside this run.
    labels = {}
    for event in sorted(events.values(), key=lambda r: r[1]):
        event[0] = labels.setdefault(event[0], len(labels)+1)
    return dict(slots=slots, priority=priority, events_ns=events, blocked=sorted(todo),
                conclusion=values.get('F'))


def main():
    parser = argparse.ArgumentParser(description='核对六步任务的等待与依赖')
    parser.add_argument('--slots', type=int, default=2, choices=range(1, 11))
    parser.add_argument('--priority', default='BCED')
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--recheck', type=int, choices=range(1, 10))
    mode.add_argument('--check', action='store_true')
    mode.add_argument('--threads', action='store_true')
    mode.add_argument('--missing', action='store_true')
    args = parser.parse_args()
    if args.check:
        if reference() != json.loads(REFERENCE.read_bytes()):
            raise SystemExit('参考表不匹配')
        print('108 组时间表与最短用时全部匹配')
        return
    if args.threads or args.missing:
        result = execute(args.slots, args.priority, args.missing)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return
    row = schedule(args.slots, args.priority, args.recheck or 5)
    for name, (slot, begin, end) in row['plan'].items():
        print(f'{name}  工位 {slot:2}  {begin:2} → {end:2}')
    print('总工作量', row['work'], '最长依赖链', row['span'], '用时', row['finish'],
          '同工位数最短', best(args.slots, row['recheck']))


if __name__ == '__main__':
    main()
