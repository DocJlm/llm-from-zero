"""Original bounded playback event model, using integer authored milliseconds.

No audio samples, codec, device, network, wall-clock input or expected fixtures
are consumed here. With 24 samples/ms all allowed boundaries are integral.
"""
import copy
import math
from dataclasses import dataclass, field
from fractions import Fraction

PRIORITY = {"cancel": 0, "request": 1, "pcm": 2, "close": 3}
ACTIVE = "active"
COMMON = {"kind", "generation", "at_ms", "event_id"}
FIELDS = {
    "request": COMMON, "cancel": COMMON,
    "pcm": COMMON | {"seq", "start_sample", "end_sample", "sample_rate",
                     "payload_tag", "model_ready_ms", "packet_arrival_ms"},
    "close": COMMON | {"chunk_count", "total_samples"},
}


def integer(value, low, high, name, multiple=1):
    if type(value) is not int or not low <= value <= high or value % multiple:
        raise ValueError(f"{name} must be a non-bool integer in [{low},{high}], multiple of {multiple}")
    return value


def validate_input(data):
    """Pure structural validation. Protocol conflicts remain replay events."""
    if not isinstance(data, dict) or set(data) != {"config", "events"}:
        raise ValueError("input must be a dict containing only config and events")
    cfg = data["config"]
    if not isinstance(cfg, dict) or set(cfg) != {
        "sample_rate", "quantum_ms", "horizon_ms", "prefill_samples", "capacity_samples"
    }:
        raise ValueError("config fields must match the frozen contract")
    integer(cfg["sample_rate"], 24000, 24000, "sample_rate")
    integer(cfg["quantum_ms"], 20, 20, "quantum_ms")
    horizon = integer(cfg["horizon_ms"], 20, 2000, "horizon_ms", 20)
    capacity = integer(cfg["capacity_samples"], 480, 48000, "capacity_samples", 480)
    integer(cfg["prefill_samples"], 480, capacity, "prefill_samples", 480)
    events = data["events"]
    if not isinstance(events, list):
        raise ValueError("events must be a list")
    ids = set()
    for event in events:
        if not isinstance(event, dict):
            raise ValueError("each event must be a dict")
        kind = event.get("kind")
        if not isinstance(kind, str) or kind not in PRIORITY:
            raise ValueError("unknown event kind")
        if set(event) != FIELDS[kind]:
            raise ValueError(f"{kind} event has missing or extra fields")
        event_id = event["event_id"]
        if not isinstance(event_id, str) or not event_id or event_id in ids:
            raise ValueError("event_id must be a unique nonempty string")
        ids.add(event_id)
        integer(event["at_ms"], 0, horizon, "at_ms")
        integer(event["generation"], 0, 3, "generation")
        if kind == "pcm":
            integer(event["seq"], 0, 31, "seq")
            start = integer(event["start_sample"], 0, 48000, "start_sample", 24)
            end = integer(event["end_sample"], 0, 48000, "end_sample", 24)
            if end <= start:
                raise ValueError("end_sample must be greater than start_sample")
            integer(event["sample_rate"], 24000, 24000, "PCM sample_rate")
            if not isinstance(event["payload_tag"], str) or not event["payload_tag"]:
                raise ValueError("payload_tag must be a nonempty authored string")
            model, arrival = event["model_ready_ms"], event["packet_arrival_ms"]
            if (model is None) != (arrival is None):
                raise ValueError("model and packet times must both be provided or both be null")
            if model is not None:
                integer(model, 0, horizon, "model_ready_ms")
                integer(arrival, 0, horizon, "packet_arrival_ms")
                if not model <= arrival <= event["at_ms"]:
                    raise ValueError("model_ready <= packet_arrival <= PCM-ready is required")
        elif kind == "close":
            count = integer(event["chunk_count"], 0, 32, "chunk_count")
            total = integer(event["total_samples"], 0, 48000, "total_samples", 24)
            if (count == 0) != (total == 0):
                raise ValueError("zero chunk_count and zero total_samples must agree")
    ordered = sorted(enumerate(events),
                     key=lambda pair: (pair[1]["at_ms"], PRIORITY[pair[1]["kind"]], pair[0]))
    requests = {}
    for _, event in ordered:
        g = event["generation"]
        if event["kind"] == "request":
            if g in requests or g != len(requests):
                raise ValueError("request generations must be unique, starting at zero and increasing")
            requests[g] = event["at_ms"]
        elif g not in requests:
            raise ValueError("generation must be requested before its PCM/close/cancel event")
        if event["kind"] == "pcm" and event["model_ready_ms"] is not None:
            if event["model_ready_ms"] < requests[g]:
                raise ValueError("model_ready cannot precede its request on the authored clock")
    return copy.deepcopy(cfg), [(i, copy.deepcopy(e)) for i, e in ordered]


@dataclass
class Generation:
    number: int
    requested: int
    status: str = ACTIVE
    accepted: dict = field(default_factory=dict)
    pending: dict = field(default_factory=dict)
    read_seq: int = 0
    read_position: int = 0
    close: dict | None = None
    first: int | None = None
    last: int | None = None
    completed: int | None = None
    cancelled: int | None = None
    failed: int | None = None
    played: int = 0
    committed: int = 0
    before_cancel: int = 0
    residual: int = 0
    peak: int = 0
    discarded: int = 0
    padding: int = 0
    duplicates: int = 0
    overflows: int = 0
    stale: int = 0
    protocol_errors: int = 0
    ignored_controls: int = 0
    duplicate_closes: int = 0
    starvation: list = field(default_factory=list)

    def queued(self):
        return sum(chunk["end_sample"] - chunk["cursor"] for chunk in self.pending.values())

    def contiguous(self):
        count, seq, position = 0, self.read_seq, self.read_position
        while seq in self.pending:
            chunk = self.pending[seq]
            if chunk["cursor"] != position:
                break
            count += chunk["end_sample"] - position
            position, seq = chunk["end_sample"], seq + 1
        return count

    def all_received(self):
        if self.close is None:
            return False
        count, total = self.close["chunk_count"], self.close["total_samples"]
        if set(self.accepted) != set(range(count)):
            return False
        position = 0
        for seq in range(count):
            chunk = self.accepted[seq]
            if chunk["start_sample"] != position:
                return False
            position = chunk["end_sample"]
        return position == total

    def consume(self, count):
        portions = []
        while count:
            chunk = self.pending[self.read_seq]
            take = min(count, chunk["end_sample"] - chunk["cursor"])
            start = chunk["cursor"]
            portions.append({"seq": self.read_seq, "start_sample": start, "end_sample": start + take})
            chunk["cursor"] += take
            self.read_position += take
            self.committed += take
            count -= take
            if chunk["cursor"] == chunk["end_sample"]:
                del self.pending[self.read_seq]
                self.read_seq += 1
        return portions


def add_interval(intervals, start, end):
    if start >= end:
        return
    if intervals and intervals[-1][1] == start:
        intervals[-1][1] = end
    else:
        intervals.append([start, end])


class Playback:
    def __init__(self, config):
        self.config = config
        self.generations = {}
        self.active = None
        self.device = None
        self.device_blocks = []
        self.event_trace = []
        self.tick_trace = []

    def snapshot(self, now):
        states = []
        for g, state in sorted(self.generations.items()):
            states.append({
                "generation": g, "status": state.status,
                "pending": [{"seq": q, "cursor": c["cursor"], "end_sample": c["end_sample"]}
                            for q, c in sorted(state.pending.items())],
                "accepted_sequences": sorted(state.accepted), "read_seq": state.read_seq,
                "read_position": state.read_position, "queued_samples": state.queued(),
                "contiguous_samples": state.contiguous(), "peak_application_samples": state.peak,
                "committed_samples": state.committed, "played_samples": state.played,
                "accepted_samples": sum(c["end_sample"] - c["start_sample"] for c in state.accepted.values()),
                "discarded_application_samples": state.discarded,
            })
        device = None
        if self.device is not None:
            device = {
                "generation": self.device["generation"], "wall_start_ms": self.device["wall_start_ms"],
                "valid_end_ms": self.device["valid_end_ms"],
                "occupied_until_ms": self.device["occupied_until_ms"],
                "remaining_valid_samples": max(0, self.device["valid_end_ms"] - now) * 24,
            }
        return {"at_ms": now, "active_generation": self.active, "device": device, "generations": states}

    def finish_if_ready(self, state, now):
        if state.status != ACTIVE or not state.all_received():
            return
        if state.played != state.close["total_samples"]:
            return
        state.status = "complete" if state.played else "complete_empty"
        state.completed = now
        if self.active == state.number:
            self.active = None

    def account_until(self, now):
        # Exactly one authored millisecond elapsed. With 24-sample-aligned
        # boundaries, this is an exact integer integration, not a real-time sleep.
        if self.device is not None:
            block = self.device
            if block["wall_start_ms"] < now <= block["valid_end_ms"]:
                state = self.generations[block["generation"]]
                state.played += 24
                state.last = now
                if state.cancelled is not None and now - 1 >= state.cancelled:
                    state.residual += 24
            if now >= block["occupied_until_ms"]:
                self.device = None
        for state in self.generations.values():
            self.finish_if_ready(state, now)

    def fail(self, state, now, reason):
        state.protocol_errors += 1
        state.status, state.failed = "failed_protocol", now
        state.discarded += state.queued()
        state.pending.clear()
        if self.active == state.number:
            self.active = None
        return reason

    def range_conflict(self, state, event):
        seq, start, end = event["seq"], event["start_sample"], event["end_sample"]
        if seq == 0 and start != 0:
            return "sequence_zero_must_start_at_zero"
        for q, prior in state.accepted.items():
            if max(start, prior["start_sample"]) < min(end, prior["end_sample"]):
                return "overlapping_sample_ranges"
            if q == seq - 1 and prior["end_sample"] != start:
                return "adjacent_sequence_gap"
            if q == seq + 1 and end != prior["start_sample"]:
                return "adjacent_sequence_gap"
        if state.close is not None:
            count, total = state.close["chunk_count"], state.close["total_samples"]
            if seq >= count or end > total or (seq == count - 1 and end != total):
                return "PCM_conflicts_with_declared_close"
        return None

    def process(self, event, now):
        g, kind = event["generation"], event["kind"]
        if kind == "request":
            state = Generation(g, now)
            self.generations[g] = state
            if self.active is not None:
                return self.fail(state, now, "new_request_while_previous_generation_active")
            self.active = g
            return "requested"
        state = self.generations[g]
        if kind == "cancel":
            if state.status != ACTIVE:
                state.ignored_controls += 1
                return "ignored_terminal_cancel"
            state.status, state.cancelled = "cancelled", now
            state.before_cancel = state.played
            state.discarded += state.queued()
            state.pending.clear()
            if self.active == g:
                self.active = None
            return "cancelled_application_queue_device_quantum_retained"
        if state.status != ACTIVE:
            state.stale += 1
            return "stale_event"
        if kind == "pcm":
            seq = event["seq"]
            if seq in state.accepted:
                prior = state.accepted[seq]
                same = all(prior[k] == event[k] for k in ("start_sample", "end_sample", "payload_tag"))
                if same:
                    state.duplicates += 1
                    return "duplicate_PCM"
                return self.fail(state, now, "conflicting_duplicate")
            reason = self.range_conflict(state, event)
            if reason:
                return self.fail(state, now, reason)
            length = event["end_sample"] - event["start_sample"]
            if state.queued() + length > self.config["capacity_samples"]:
                state.overflows += 1
                return "overflow_backpressure_required"
            state.accepted[seq] = copy.deepcopy(event)
            state.pending[seq] = {**event, "cursor": event["start_sample"]}
            state.peak = max(state.peak, state.queued())
            return "accepted_PCM"
        # A close records a finite boundary, not a promise that missing data arrived.
        declared = {"chunk_count": event["chunk_count"], "total_samples": event["total_samples"]}
        if state.close is not None:
            if any(state.close[k] != declared[k] for k in declared):
                return self.fail(state, now, "conflicting_close")
            state.duplicate_closes += 1
            return "duplicate_close"
        state.close = {**declared, "at_ms": now}
        count, total = declared["chunk_count"], declared["total_samples"]
        for seq, chunk in state.accepted.items():
            if seq >= count or chunk["end_sample"] > total or (seq == count - 1 and chunk["end_sample"] != total):
                return self.fail(state, now, "close_conflicts_with_accepted_PCM")
        self.finish_if_ready(state, now)
        return "closed_boundary_recorded"

    def tick(self, now):
        before = self.snapshot(now)
        reason = "no_active_generation"
        block = None
        if self.active is not None:
            state = self.generations[self.active]
            contiguous = state.contiguous()
            final_available = state.all_received()
            can_start = state.first is not None or contiguous >= self.config["prefill_samples"] or final_available
            if not can_start:
                reason = "waiting_for_contiguous_prefill"
            elif not contiguous:
                reason = "no_contiguous_PCM"
            elif contiguous < 480 and not final_available:
                reason = "partial_quantum_waiting_for_more_PCM_or_close"
            else:
                if self.device is not None:
                    raise AssertionError("previous authored device quantum is still occupied")
                count = min(480, contiguous)
                start_sample = state.read_position
                portions = state.consume(count)
                block = {
                    "generation": state.number, "wall_start_ms": now,
                    "valid_end_ms": now + count // 24, "occupied_until_ms": now + 20,
                    "start_sample": start_sample, "end_sample": start_sample + count,
                    "valid_samples": count, "device_padding_samples": 480 - count, "portions": portions,
                }
                state.padding += 480 - count
                if state.first is None:
                    state.first = now
                self.device = block
                self.device_blocks.append(block)
                reason = "submitted_valid_PCM"
        self.tick_trace.append({"at_ms": now, "reason": reason, "before": before,
                                "block": block, "after": self.snapshot(now)})

    def observe_wait(self, now):
        if self.active is None:
            return
        state = self.generations[self.active]
        if state.first is None:
            return
        own_device = self.device is not None and self.device["generation"] == state.number
        if own_device and now < self.device["occupied_until_ms"]:
            # Valid playback or explicit final-device padding, neither starvation.
            return
        add_interval(state.starvation, now, now + 1)

    def summarize(self, state, horizon):
        blocks = [b for b in self.device_blocks if b["generation"] == state.number]
        spans = []
        for b in blocks:
            add_interval(spans, b["wall_start_ms"], min(horizon, b["valid_end_ms"]))
        status = "incomplete_at_horizon" if state.status == ACTIVE else state.status
        classified = {k: [] for k in ("closed_stall", "terminal_wait", "wait_before_cancel",
                                     "open_starvation", "wait_before_failure")}
        for start, end in state.starvation:
            if any(b["wall_start_ms"] >= end for b in blocks):
                kind = "closed_stall"
            elif status in ("complete", "complete_empty"):
                kind = "terminal_wait"
            elif status == "cancelled":
                kind = "wait_before_cancel"
            elif status == "failed_protocol":
                # Preserve a failure-associated wait separately; none of the
                # frozen positive fixtures relies on inventing a completion.
                kind = "wait_before_failure"
            else:
                kind = "open_starvation"
            classified[kind].append([start, end])
        result = {
            "generation": state.number, "request_ms": state.requested, "status": status,
            "first_valid_start_ms": state.first, "last_valid_end_ms": state.last,
            "completed_at_ms": state.completed, "played_samples": state.played,
            "ttfa_ms": state.first - state.requested if state.first is not None else None,
            "peak_application_samples": state.peak, "duplicate_events": state.duplicates,
            "overflow_events": state.overflows, "stale_events": state.stale,
            "protocol_error_events": state.protocol_errors, "ignored_control_events": state.ignored_controls,
            "duplicate_close_events": state.duplicate_closes,
            "discarded_application_samples": state.discarded,
            "device_padding_samples": state.padding, "residual_after_cancel_samples": state.residual,
            "cancelled_at_ms": state.cancelled, "failed_at_ms": state.failed,
            "played_before_cancel_samples": state.before_cancel,
            "committed_samples": state.committed,
            "accepted_samples": sum(c["end_sample"] - c["start_sample"] for c in state.accepted.values()),
            "pending_final_samples": state.queued(),
            "declared_close": state.close,
            "missing_sequences": ([q for q in range(state.close["chunk_count"]) if q not in state.accepted]
                                  if state.close is not None else None),
            "accepted_chunks": [state.accepted[q] for q in sorted(state.accepted)],
            "content_spans_ms": spans, "raw_starvation_intervals_ms": state.starvation,
        }
        for kind, intervals in classified.items():
            result[kind + "_intervals_ms"] = intervals
            result[kind + "_ms"] = sum(b - a for a, b in intervals)
        return result


def simulate(data):
    config, ordered = validate_input(data)
    player = Playback(config)
    by_time = {}
    for index, event in ordered:
        by_time.setdefault(event["at_ms"], []).append((index, event))
    horizon = config["horizon_ms"]
    for now in range(horizon + 1):
        player.account_until(now)
        for index, event in by_time.get(now, []):
            before = player.snapshot(now)
            reason = player.process(event, now)
            player.event_trace.append({"input_index": index, "event": event, "reason": reason,
                                       "before": before, "after": player.snapshot(now)})
        if now < horizon:
            if now % 20 == 0:
                player.tick(now)
            player.observe_wait(now)
    return {
        "kind": "authored_playback_events_not_device_measurement", "config": config,
        "generations": [player.summarize(s, horizon) for _, s in sorted(player.generations.items())],
        "device_blocks": player.device_blocks, "event_trace": player.event_trace,
        "tick_trace": player.tick_trace,
        "clock": {"origin": "authored request scenario", "unit": "integer milliseconds",
                  "samples_per_ms": 24, "real_time_waits": False},
    }


def producer_metrics(reference, events):
    """Separate evaluation helper. Reference is never fed to simulate."""
    total = reference["planned_samples"]
    integer(total, 0, 48000, "planned_samples", 24)
    duration = Fraction(total, 24)
    intervals = reference["producer_intervals_ms"]
    result = {"planned_content_ms": float(duration), "compute_ms": None,
              "compute_RTF": None, "producer_wall_RTF": None,
              "last_pcm_ready_ms": None, "all_PCM_ready_ratio": None}
    if duration == 0:
        return result
    request = reference["request_ms"]
    if intervals is not None:
        last, busy = request, 0
        for start, end in intervals:
            if type(start) is not int or type(end) is not int or not last <= start < end:
                raise ValueError("producer intervals must be ordered, disjoint integer intervals")
            busy += end - start
            last = end
        if intervals:
            result.update(compute_ms=busy, compute_RTF=float(Fraction(busy, 1) / duration),
                          producer_wall_RTF=float(Fraction(last - request, 1) / duration))
    count = integer(reference["planned_chunk_count"], 0, 32, "planned_chunk_count")
    received, conflict = {}, False
    for event in sorted(events, key=lambda e: e["at_ms"]):
        if event["kind"] != "pcm" or event["generation"] != reference["generation"]:
            continue
        seq = event["seq"]
        if seq in received:
            if any(received[seq][key] != event[key] for key in ("start_sample", "end_sample", "payload_tag")):
                conflict = True
        else:
            received[seq] = event
    position = 0
    covered = not conflict and set(received) == set(range(count))
    if covered:
        for seq in range(count):
            if received[seq]["start_sample"] != position:
                covered = False
            position = received[seq]["end_sample"]
    if covered and position == total:
        latest = max(e["at_ms"] for e in received.values())
        result["last_pcm_ready_ms"] = latest
        result["all_PCM_ready_ratio"] = float(Fraction(latest - request, 1) / duration)
    return result


def overlap_arithmetic(left, right, overlap, left_weights, right_weights):
    """Values are authored index markers, not an audio-quality experiment."""
    integer(overlap, 1, min(len(left), len(right)), "overlap")
    if len(left_weights) != overlap or len(right_weights) != overlap:
        raise ValueError("one weight is required for each overlapping position")
    for value in left + right + left_weights + right_weights:
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
            raise ValueError("finite numeric index markers and weights required")
    weighted = [float(Fraction(str(left[-overlap + i])) * Fraction(str(left_weights[i]))
                      + Fraction(str(right[i])) * Fraction(str(right_weights[i]))) for i in range(overlap)]
    return {"naive": left + right, "owned_crop": left + right[overlap:],
            "weighted": left[:-overlap] + weighted + right[overlap:],
            "unweighted_overlap": [left[-overlap + i] + right[i] for i in range(overlap)]}
