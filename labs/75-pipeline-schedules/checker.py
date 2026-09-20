"""Check saved relations against literal queues; never run a second scheduler."""

FILL = ("F0", "F1", "F2", "F3", "F4", "F5", "F6", "F7",
        "B0", "B1", "B2", "B3", "B4", "B5", "B6", "B7")
ONE_F_ONE_B = (
    ("F0", "F1", "F2", "F3", "B0", "F4", "B1", "F5", "B2", "F6", "B3", "F7", "B4", "B5", "B6", "B7"),
    ("F0", "F1", "F2", "B0", "F3", "B1", "F4", "B2", "F5", "B3", "F6", "B4", "F7", "B5", "B6", "B7"),
    ("F0", "F1", "B0", "F2", "B1", "F3", "B2", "F4", "B3", "F5", "B4", "F6", "B5", "F7", "B6", "B7"),
    ("F0", "B0", "F1", "B1", "F2", "B2", "F3", "B3", "F4", "B4", "F5", "B5", "F6", "B6", "F7", "B7"),
)


def demand(check, label, condition, observed=None):
    detail = {"label": label, "passed": bool(condition)}
    if observed is not None:
        detail["observed"] = observed
    check["details"].append(detail)
    if not condition:
        raise ValueError(label)


def check_timeline(config, durations, schedule, timeline, checks):
    """Inspect existing IDs, predecessors and intervals; no event creation/clock advancement."""
    queues = [list(FILL) for _ in range(4)] if schedule == "fill_drain_fifo_backward" else [list(q) for q in ONE_F_ONE_B]
    expected_ids = {f"s{s}/{phase}{m}" for s in range(4) for phase in ("F", "B") for m in range(8)}
    events = {}

    def group(name, function):
        check = {"name": name, "status": "running", "details": []}
        checks.append(check)
        try:
            function(check)
            check["status"] = "passed"
        except BaseException:
            check["status"] = "failed"
            raise

    def coverage(c):
        demand(c, "fixed stage/microbatch and schedule", config["stage_count"] == 4 and
               config["microbatch_count"] == 8 and schedule in ("fill_drain_fifo_backward", "synchronous_1f1b"))
        demand(c, "oracle matches frozen literal contract", config["independent_queue_oracle"] ==
               {"fill_drain_all_stages": list(FILL), "one_f_one_b": [list(q) for q in ONE_F_ONE_B]})
        demand(c, "64 recorded events", len(timeline["events"]) == 64)
        for event in timeline["events"]:
            identity = event["id"]
            demand(c, "unique expected event " + identity, identity in expected_ids and identity not in events)
            events[identity] = event
            demand(c, "identity fields " + identity, type(event["stage"]) is int and
                   type(event["microbatch"]) is int and event["phase"] in ("F", "B") and
                   identity == f"s{event['stage']}/{event['phase']}{event['microbatch']}")
            demand(c, "completed version zero " + identity, event["status"] == "completed" and
                   type(event["logical_version"]) is int and event["logical_version"] == 0)
        demand(c, "full canonical event coverage", set(events) == expected_ids)
        demand(c, "generated local queues agree with independent oracle", timeline["queues"] == queues)
        demand(c, "all queue positions exhausted after completion", timeline["queue_positions"] == [16] * 4)
        demand(c, "all 64 attempts and completions", timeline["event_calls"] == {"attempted": 64, "completed": 64})
        demand(c, "timeline complete", timeline["complete"] is True)
    group("event_coverage", coverage)

    def dependencies(c):
        for stage, queue in enumerate(queues):
            previous = None
            for token in queue:
                identity = f"s{stage}/{token}"
                event = events[identity]
                phase, microbatch = token[0], int(token[1:])
                required = set()
                if previous is not None:
                    required.add(previous)
                if phase == "F" and stage > 0:
                    required.add(f"s{stage - 1}/F{microbatch}")
                if phase == "B":
                    required.add(f"s{stage}/F{microbatch}")
                    if stage < 3:
                        required.add(f"s{stage + 1}/B{microbatch}")
                demand(c, "exact required predecessors " + identity, event["predecessors"] == sorted(required))
                demand(c, "nonnegative integer times " + identity, type(event["start"]) is int and
                       type(event["end"]) is int and event["start"] >= 0 and event["end"] > event["start"])
                duration = durations["forward_duration" if phase == "F" else "backward_duration"][stage]
                demand(c, "fixed positive duration " + identity, type(event["duration"]) is int and
                       event["duration"] == duration and duration > 0 and event["end"] == event["start"] + duration)
                predecessor_end = max((events[p]["end"] for p in required), default=0)
                demand(c, "start equals maximum predecessor end " + identity, event["start"] == predecessor_end)
                if previous is not None:
                    demand(c, "serial device does not overlap " + identity, events[previous]["end"] <= event["start"])
                previous = identity
    group("independent_predecessors", dependencies)

    def logs(c):
        log = timeline["event_log"]
        demand(c, "128 start/end records", len(log) == 128)
        expected = {(identity, action) for identity in expected_ids for action in ("start", "end")}
        found = []
        keys = []
        for row in log:
            key = (row["id"], row["action"])
            demand(c, "log points to existing event phase", key in expected)
            found.append(key)
            demand(c, "log time agrees with event", type(row["time"]) is int and
                   row["time"] == events[row["id"]][row["action"]])
            keys.append((row["time"], 0 if row["action"] == "end" else 1))
        demand(c, "each start/end appears once", len(set(found)) == 128 and set(found) == expected)
        demand(c, "at equal t every end precedes every start", keys == sorted(keys))
    group("same_time_event_order", logs)

    def activation(c):
        intervals = {}
        demand(c, "32 activation intervals", len(timeline["activation_intervals"]) == 32)
        for saved in timeline["activation_intervals"]:
            key = (saved["stage"], saved["microbatch"])
            demand(c, "unique activation coordinates", key not in intervals and key in {(s, m) for s in range(4) for m in range(8)})
            stage, microbatch = key
            expected = {"stage": stage, "microbatch": microbatch,
                        "start": events[f"s{stage}/F{microbatch}"]["start"],
                        "end": events[f"s{stage}/B{microbatch}"]["end"],
                        "bytes": config["saved_activation_bytes_per_microbatch_by_stage"][stage]}
            demand(c, "interval endpoints from saved F/B", saved == expected)
            intervals[key] = expected
        # Query interval membership at saved change points; do not increment/decrement candidate counters.
        times = sorted({e[point] for e in events.values() for point in ("start", "end")})
        snapshots = timeline["activation_snapshots"]
        demand(c, "all change times exactly once", [snap["time"] for snap in snapshots] == times)
        peaks = [0] * 4
        for snap in snapshots:
            t = snap["time"]
            active = [[m for m in range(8) if intervals[s, m]["start"] <= t < intervals[s, m]["end"]] for s in range(4)]
            counts = [len(a) for a in active]
            payload = [counts[s] * config["saved_activation_bytes_per_microbatch_by_stage"][s] for s in range(4)]
            demand(c, "half-open active set at " + str(t), snap["active_microbatches"] == active)
            demand(c, "counts and bytes at " + str(t), snap["counts"] == counts and snap["bytes"] == payload)
            peaks = [max(peaks[s], counts[s]) for s in range(4)]
        demand(c, "all declared state released", snapshots[-1]["counts"] == [0] * 4)
        demand(c, "independent interval peaks", timeline["stats"]["inflight_peaks"] == peaks)
        demand(c, "paper queue-only peak condition", peaks == config["paper_expected_inflight_peaks"][schedule])
        demand(c, "peak declared bytes", timeline["stats"]["payload_peaks_bytes"] ==
               [peaks[s] * config["saved_activation_bytes_per_microbatch_by_stage"][s] for s in range(4)])
    group("half_open_activation_intervals", activation)

    def stats(c):
        duration = max(e["end"] for e in events.values())
        busy = [sum(e["duration"] for e in events.values() if e["stage"] == s) for s in range(4)]
        saved = timeline["stats"]
        demand(c, "final time from all completed events", timeline["time"] == saved["makespan"] == duration)
        demand(c, "busy from recorded work and fixed input", busy == saved["busy_by_stage"] ==
               [8 * (durations["forward_duration"][s] + durations["backward_duration"][s]) for s in range(4)])
        demand(c, "stage idle and utilization denominators", saved["idle_by_stage"] == [duration - b for b in busy] and
               saved["utilization_fractions"] == [[b, duration] for b in busy])
        demand(c, "total device time accounting", saved["total_device_busy"] == sum(busy) and
               saved["total_device_idle"] == 4 * duration - sum(busy))
        if durations["id"] == "balanced":
            paper = config["paper_expected_balanced"]
            demand(c, "balanced paper makespan", duration == paper["makespan"])
            demand(c, "balanced busy and idle", busy == [paper["busy_time_per_stage"]] * 4 and
                   saved["idle_by_stage"] == [paper["idle_time_per_stage"]] * 4)
            demand(c, "two distinct balanced ratio denominators", paper["bubble_over_ideal"] == [9, 24] and
                   paper["idle_over_total"] == [9, 33])
        c["observed_stats"] = dict(saved)
    group("saved_time_statistics", stats)

    def boundary(c):
        end = max(e["end"] for e in events.values())
        backwards = [e for e in events.values() if e["phase"] == "B"]
        demand(c, "all 32 B events completed before boundary", len(backwards) == 32 and
               all(e["status"] == "completed" and e["end"] <= end for e in backwards))
        demand(c, "one logical version marker and zero optimizer", timeline["logical_update_boundary"] ==
               {"time": end, "from_version": 0, "to_version": 1,
                "backward_events_completed": 32, "numeric_optimizer_calls": 0})
    group("logical_update_boundary", boundary)
