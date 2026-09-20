"""A fixed, zero-communication event model. This module never trains a model."""


def local_queue(stage, stages, microbatches, schedule):
    if schedule == "fill_drain_fifo_backward":
        return [("F", m) for m in range(microbatches)] + [("B", m) for m in range(microbatches)]
    if schedule != "synchronous_1f1b":
        raise ValueError("Unknown schedule")
    warmup = min(microbatches, stages - stage)
    queue = [("F", m) for m in range(warmup)]
    next_forward = warmup
    for microbatch in range(microbatches):
        queue.append(("B", microbatch))
        if next_forward < microbatches:
            queue.append(("F", next_forward))
            next_forward += 1
    return queue


def event_id(stage, phase, microbatch):
    return f"s{stage}/{phase}{microbatch}"


def simulate(config, durations, schedule, sink, persist):
    """Run exactly one fixed case; every partial event is held by the caller's sink."""
    stages, microbatches = config["stage_count"], config["microbatch_count"]
    queues = [local_queue(s, stages, microbatches, schedule) for s in range(stages)]
    sink.update({"complete": False, "time": 0, "queues": [[p + str(m) for p, m in q] for q in queues],
                 "queue_positions": [0] * stages, "events": [], "event_log": [],
                 "activation_intervals": [], "activation_snapshots": [],
                 "event_calls": {"attempted": 0, "completed": 0}})
    completed, running = set(), {}
    active = [set() for _ in range(stages)]
    intervals = {}
    peaks = [0] * stages
    t = 0
    expected_events = 2 * stages * microbatches
    while len(completed) < expected_events:
        sink["time"] = t
        # Finish all equal-time work before starting any new work.
        for s in sorted(tuple(running)):
            event = running[s]
            if event["end"] != t:
                continue
            event["status"] = "completed"
            completed.add(event["id"])
            sink["event_calls"]["completed"] += 1
            sink["event_log"].append({"action": "end", "id": event["id"], "time": t})
            if event["phase"] == "B":
                active[s].remove(event["microbatch"])
                intervals[(s, event["microbatch"])]["end"] = t
            del running[s]
            persist()

        for s in range(stages):
            index = sink["queue_positions"][s]
            if s in running or index == len(queues[s]):
                continue
            phase, m = queues[s][index]
            dependencies = []
            if index:
                previous_phase, previous_m = queues[s][index - 1]
                dependencies.append(event_id(s, previous_phase, previous_m))
            if phase == "F" and s:
                dependencies.append(event_id(s - 1, "F", m))
            if phase == "B":
                dependencies.append(event_id(s, "F", m))
                if s + 1 < stages:
                    dependencies.append(event_id(s + 1, "B", m))
            dependencies = sorted(set(dependencies))
            if any(identity not in completed for identity in dependencies):
                continue
            duration = durations["forward_duration" if phase == "F" else "backward_duration"][s]
            if type(duration) is not int or duration <= 0:
                raise ValueError("Only positive integer assumed durations are allowed")
            event = {"id": event_id(s, phase, m), "stage": s, "phase": phase,
                     "microbatch": m, "start": t, "end": t + duration, "duration": duration,
                     "predecessors": dependencies, "status": "running", "logical_version": 0}
            sink["events"].append(event)
            running[s] = event
            sink["queue_positions"][s] += 1
            sink["event_calls"]["attempted"] += 1
            sink["event_log"].append({"action": "start", "id": event["id"], "time": t})
            if phase == "F":
                active[s].add(m)
                interval = {"stage": s, "microbatch": m, "start": t, "end": None,
                            "bytes": config["saved_activation_bytes_per_microbatch_by_stage"][s]}
                intervals[(s, m)] = interval
                sink["activation_intervals"].append(interval)
            persist()

        counts = [len(items) for items in active]
        peaks = [max(old, now) for old, now in zip(peaks, counts)]
        sink["activation_snapshots"].append({"time": t, "active_microbatches": [sorted(a) for a in active],
            "counts": counts, "bytes": [count * size for count, size in
                zip(counts, config["saved_activation_bytes_per_microbatch_by_stage"])]})
        persist()
        if len(completed) == expected_events:
            if running or any(active) or any(pos != len(q) for pos, q in zip(sink["queue_positions"], queues)):
                raise ValueError("Completed event count disagrees with live state")
            break
        if not running:
            raise ValueError("Blocked queue: unfinished work has no running predecessor")
        t = min(event["end"] for event in running.values())

    busy = [sum(event["duration"] for event in sink["events"] if event["stage"] == s)
            for s in range(stages)]
    sink["stats"] = {"makespan": t, "busy_by_stage": busy, "idle_by_stage": [t - v for v in busy],
                     "utilization_fractions": [[v, t] for v in busy],
                     "total_device_busy": sum(busy), "total_device_idle": stages * t - sum(busy),
                     "inflight_peaks": peaks, "payload_peaks_bytes": [count * size for count, size in
                         zip(peaks, config["saved_activation_bytes_per_microbatch_by_stage"])]}
    sink["logical_update_boundary"] = {"time": t, "from_version": 0, "to_version": 1,
                                       "backward_events_completed": stages * microbatches,
                                       "numeric_optimizer_calls": 0}
    sink["complete"] = True
    persist()
