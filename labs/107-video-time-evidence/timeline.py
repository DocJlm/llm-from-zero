"""Exact, finite video-timing examples. No media, file, network or model I/O.

The caller supplies a strict authored timeline and operation arguments. Neither
ground-truth event intervals nor an expected-output object enter this module.
"""
from bisect import bisect_right
from dataclasses import dataclass
from fractions import Fraction
import re


class TimelineError(ValueError):
    def __init__(self, code, message):
        self.code = code
        super().__init__(message)


def require(condition, code, message):
    if not condition:
        raise TimelineError(code, message)


def keys(obj, required, optional=()):
    require(type(obj) is dict, 'invalid_object', 'Expected a dictionary.')
    require(set(required) <= obj.keys(), 'missing_field', 'Required fields are missing.')
    require(obj.keys() <= set(required) | set(optional), 'unexpected_field', 'Unexpected fields supplied.')


def label(value):
    require(type(value) is str and bool(value.strip()), 'invalid_label', 'Expected a nonempty label.')
    return value


def tick(value, code='invalid_tick'):
    require(type(value) is str and re.fullmatch(r'[+-]?[0-9]+', value) is not None,
            code, 'Tick must be an integer decimal string.')
    n = int(value)
    require(-(2**63) <= n < 2**63, 'tick_out_of_int64', 'Tick exceeds signed64 range.')
    return n


def fraction(value):
    require(type(value) is str, 'invalid_fraction', 'Seconds must be exact strings.')
    try:
        return Fraction(value)
    except (ValueError, ZeroDivisionError) as exc:
        raise TimelineError('invalid_fraction', 'Not a finite rational string.') from exc


def time_base(value):
    require(type(value) is list and len(value) == 2 and
            all(type(v) is int and v > 0 for v in value),
            'invalid_time_base', 'Time base must contain two positive integers.')
    return Fraction(*value)


def interval(value):
    require(type(value) is list and len(value) == 2, 'invalid_interval', 'Expected two endpoints.')
    start, end = map(fraction, value)
    require(start < end, 'invalid_interval', 'Interval must have positive length.')
    return start, end


@dataclass(frozen=True)
class Frame:
    frame_id: str
    pts: int
    duration: int | None
    content_id: str
    card: str
    lamp_on: bool


@dataclass(frozen=True)
class Timeline:
    source_id: str
    tb: Fraction
    origin: int
    end: int
    provenance: str
    frames: tuple[Frame, ...]

    def seconds(self, frame):
        # Subtract integer ticks before exporting or converting for display.
        return (frame.pts - self.origin) * self.tb

    @property
    def length(self):
        return (self.end - self.origin) * self.tb

    def coordinates(self):
        return {'source_id': self.source_id, 'time_base': [self.tb.numerator, self.tb.denominator],
                'origin_tick': str(self.origin), 'end_tick': str(self.end),
                'timestamp_provenance': self.provenance, 'end': str(self.length)}

    def normalized(self):
        return {**self.coordinates(), 'times': [str(self.seconds(f)) for f in self.frames],
                'durations': [str(f.duration * self.tb) if f.duration is not None else None for f in self.frames],
                'source_frame_count': len(self.frames),
                'unique_content_count': len({f.content_id for f in self.frames}),
                'frames': [{'frame_id': f.frame_id, 'pts_tick': str(f.pts),
                            'duration_tick': str(f.duration) if f.duration is not None else None,
                            'time': str(self.seconds(f)), 'content_id': f.content_id,
                            'state': {'card': f.card, 'lamp_on': f.lamp_on}} for f in self.frames]}


def normalize(source):
    keys(source, ['source_id', 'time_base', 'origin_tick', 'end_tick', 'timestamp_provenance', 'frames'])
    name = label(source['source_id'])
    provenance = label(source['timestamp_provenance'])
    tb = time_base(source['time_base'])
    origin, end = tick(source['origin_tick']), tick(source['end_tick'])
    require(type(source['frames']) is list, 'invalid_frames', 'Frames must be a list.')
    frames = []
    # Parse all field types/ranges before cross-field ordering and duration checks.
    for row in source['frames']:
        keys(row, ['frame_id', 'pts_tick', 'duration_tick', 'content_id', 'state'])
        require(row['pts_tick'] is not None, 'missing_pts', 'Strict route needs original PTS.')
        p = tick(row['pts_tick'])
        duration = tick(row['duration_tick']) if row['duration_tick'] is not None else None
        if duration is not None:
            require(duration > 0, 'invalid_duration', 'Use positive ticks or null for unknown.')
        keys(row['state'], ['card', 'lamp_on'])
        require(type(row['state']['lamp_on']) is bool, 'invalid_state', 'Lamp state must be boolean.')
        frames.append(Frame(label(row['frame_id']), p, duration, label(row['content_id']),
                            label(row['state']['card']), row['state']['lamp_on']))
    require(origin < end, 'invalid_segment', 'Segment end must follow its origin.')
    seen = set()
    previous = None
    for f in frames:
        require(f.frame_id not in seen, 'duplicate_frame_id', 'Source frame IDs must be unique.')
        seen.add(f.frame_id)
        require(previous is None or f.pts > previous, 'non_increasing_pts', 'Presentation PTS must strictly increase.')
        require(origin <= f.pts < end, 'pts_out_of_segment', 'Frame PTS outside declared segment.')
        previous = f.pts
    for i, f in enumerate(frames):
        if f.duration is None:
            continue
        require(f.pts + f.duration <= end, 'duration_exceeds_end', 'Duration exceeds declared end.')
        if i + 1 < len(frames):
            require(f.pts + f.duration <= frames[i+1].pts, 'overlapping_duration', 'Known frame spans overlap.')
    return Timeline(name, tb, origin, end, provenance, tuple(frames))


def sample(timeline, queries, policy, max_error=None):
    require(policy in ('nearest_pts', 'causal_previous', 'hold_interval'), 'unknown_policy', 'Unknown sampling policy.')
    require(type(queries) is list, 'invalid_queries', 'Queries must be a list.')
    points = [fraction(q) for q in queries]
    tolerance = fraction(max_error) if max_error is not None else None
    require(tolerance is None or tolerance >= 0, 'invalid_tolerance', 'Tolerance cannot be negative.')
    require(policy != 'hold_interval' or tolerance is None, 'incompatible_tolerance', 'Hold tests coverage, not PTS distance.')
    times = [timeline.seconds(f) for f in timeline.frames]
    rows = []
    for q in points:
        row = {'query': str(q), 'status': None, 'frame_id': None, 'signed_error': None,
               'abs_error': None, 'future': None, 'candidate': None}
        if not 0 <= q < timeline.length:
            row['status'] = 'out_of_segment'
        elif not times:
            row['status'] = 'no_frame'
        else:
            chosen = None
            if policy == 'nearest_pts':
                chosen = min(range(len(times)), key=lambda i: (abs(times[i]-q), times[i]))
            else:
                i = bisect_right(times, q) - 1
                if i < 0:
                    row['status'] = 'no_past_frame' if policy == 'causal_previous' else 'uncovered'
                elif policy == 'causal_previous':
                    chosen = i
                else:
                    f = timeline.frames[i]
                    if f.duration is None:
                        row['status'] = 'unknown_duration'
                    elif q < times[i] + f.duration * timeline.tb:
                        chosen = i
                    else:
                        row['status'] = 'uncovered'
            if chosen is not None:
                f = timeline.frames[chosen]
                error = times[chosen] - q
                row['candidate'] = {'frame_id': f.frame_id, 'pts_tick': str(f.pts),
                                    'time': str(times[chosen]), 'signed_error': str(error),
                                    'abs_error': str(abs(error)), 'future': error > 0}
                if tolerance is not None and abs(error) > tolerance:
                    row['status'] = 'too_far'
                else:
                    row.update(status='selected', frame_id=f.frame_id, signed_error=str(error),
                               abs_error=str(abs(error)), future=error > 0)
        rows.append(row)
    selected_ids = {r['frame_id'] for r in rows if r['status'] == 'selected'}
    selected = [f for f in timeline.frames if f.frame_id in selected_ids]
    successes = sum(r['status'] == 'selected' for r in rows)
    return {**timeline.coordinates(), 'policy': policy, 'max_error': str(tolerance) if tolerance is not None else None,
            'queries': [r['query'] for r in rows], 'frames': [r['frame_id'] for r in rows],
            'statuses': [r['status'] for r in rows], 'signed_errors': [r['signed_error'] for r in rows],
            'abs_errors': [r['abs_error'] for r in rows], 'future': [r['future'] for r in rows],
            'records': rows, 'successes': successes, 'query_count': len(rows),
            'success_fraction': str(Fraction(successes, len(rows))) if rows else None,
            'unique_frames': len(selected_ids), 'unique_contents': len({f.content_id for f in selected}),
            'tie_policy': 'earlier_pts',
            'lamp_evidence': 'observed' if any(f.lamp_on for f in selected) else 'unobserved',
            'evidence_scope': 'Authored frame-state visibility, not image recognition or event absence.'}


def crop(timeline, limits, selection, reset_origin):
    start, end = interval(limits)
    origin = fraction(reset_origin)
    require(origin == start, 'invalid_clip_origin', 'This contract resets to the explicit requested clip start.')
    require(selection in ('pts_inside', 'interval_overlap'), 'unknown_selection', 'Unknown crop membership policy.')
    chosen, clipped, unknown = [], [], []
    for i, f in enumerate(timeline.frames):
        t = timeline.seconds(f)
        if selection == 'pts_inside':
            if start <= t < end:
                chosen.append(f)
        elif f.duration is None:
            possible_end = timeline.seconds(timeline.frames[i+1]) if i+1 < len(timeline.frames) else timeline.length
            if max(t, start) < min(possible_end, end):
                unknown.append(f.frame_id)
        else:
            left, right = max(t, start), min(t + f.duration * timeline.tb, end)
            if left < right:
                chosen.append(f)
                clipped.append((left, right))
    reset = [timeline.seconds(f)-origin for f in chosen]
    result = {**timeline.coordinates(), 'selection': selection, 'requested_interval': [str(start), str(end)],
              'reset_origin': str(origin), 'frames': [f.frame_id for f in chosen],
              'reset_pts': list(map(str, reset)), 'inverse_source_times': [str(t+origin) for t in reset],
              'unknown_duration_frames': unknown}
    if selection == 'interval_overlap':
        result.update(clipped_intervals=[[str(a), str(b)] for a,b in clipped],
                      reset_intervals=[[str(a-origin), str(b-origin)] for a,b in clipped],
                      union_duration=str(sum((b-a for a,b in clipped), Fraction(0))))
    return result


def packet_order(table):
    keys(table, ['id', 'time_base', 'origin_tick', 'packets', 'scope'])
    tb, origin = time_base(table['time_base']), tick(table['origin_tick'])
    require(type(table['packets']) is list, 'invalid_packets', 'Packets must be a list.')
    packets, ids = [], set()
    for row in table['packets']:
        keys(row, ['id', 'pts_tick', 'dts_tick', 'pict_type'])
        name = label(row['id'])
        require(name not in ids, 'duplicate_packet_id', 'Packet IDs must be unique.')
        ids.add(name)
        p, d = tick(row['pts_tick']), tick(row['dts_tick'])
        require(p >= d, 'invalid_packet_clock', 'This authored table requires PTS >= DTS.')
        require(not packets or d >= packets[-1][2], 'non_increasing_dts', 'Input packet decode order must not go backward.')
        packets.append((name, p, d, label(row['pict_type'])))
    ordered = sorted(packets, key=lambda row: row[1])
    return {'table_id': table['id'], 'decode_ids': [p[0] for p in packets],
            'presentation_ids': [p[0] for p in ordered], 'all_pts_ge_dts': all(p[1] >= p[2] for p in packets),
            'origin_relative_presentation_times': [str((p[1]-origin)*tb) for p in ordered],
            'records': [{'packet_id': n, 'pts_tick': str(p), 'dts_tick': str(d), 'pict_type': k} for n,p,d,k in packets],
            'scope': table['scope']}


ARGUMENTS = {
    'normalize': ([], []),
    'sample': (['queries', 'policy'], ['max_error']),
    'uniform_slots': (['count', 'policy'], ['max_error']),
    'crop': (['interval', 'selection', 'reset_origin'], []),
    'packet_order': (['packet_table'], []),
    'rate_counterexample': (['frame_index', 'assumed_constant_rate', 'authored_count_over_span_rate'], []),
    'audio_clock': (['audio_time_base', 'audio_start_tick', 'sample_offset'], []),
    'interval_iou': (['truth', 'predictions'], []),
    'affine_clock': (['scale', 'offset', 'local_times'], []),
    'tick_precision': (['origin_tick', 'pts_tick', 'time_base'], []),
}


def execute(source, operation, arguments, *, packets=None):
    require(type(operation) is str and operation in ARGUMENTS, 'unknown_operation', 'Unknown operation.')
    timeline = normalize(source)
    keys(arguments, *ARGUMENTS[operation])
    a = arguments
    if operation == 'normalize':
        return timeline.normalized()
    if operation in ('sample', 'uniform_slots'):
        if 'max_error' in a:
            fraction(a['max_error'])  # Explicit null is not an omitted tolerance.
        if operation == 'uniform_slots':
            count = a['count']
            require(type(count) is int and count > 0, 'invalid_count', 'Slot count must be a positive integer.')
            queries = [str(Fraction(2*j+1, 2*count)*timeline.length) for j in range(count)]
        else:
            queries = a['queries']
        return sample(timeline, queries, a['policy'], a.get('max_error'))
    if operation == 'crop':
        return crop(timeline, a['interval'], a['selection'], a['reset_origin'])
    if operation == 'packet_order':
        require(type(packets) is dict and packets.get('id') == a['packet_table'], 'missing_packet_table', 'Selected packet table not supplied.')
        return packet_order(packets)
    if operation == 'rate_counterexample':
        i = a['frame_index']
        require(type(i) is int and 0 <= i < len(timeline.frames), 'invalid_frame_index', 'Frame index outside source.')
        rate, average = fraction(a['assumed_constant_rate']), fraction(a['authored_count_over_span_rate'])
        require(rate > 0 and average > 0, 'invalid_rate', 'Rates must be positive.')
        true = timeline.seconds(timeline.frames[i])
        return {'true_time': str(true), 'index_over_constant': str(i/rate), 'constant_signed_error': str(i/rate-true),
                'index_over_average': str(i/average), 'average_signed_error': str(i/average-true),
                'actual_count_over_span': str(Fraction(len(timeline.frames))/timeline.length)}
    if operation == 'audio_clock':
        tb = time_base(a['audio_time_base'])
        start, offset = tick(a['audio_start_tick']), tick(a['sample_offset'])
        require(offset >= 0, 'invalid_sample_offset', 'Sample offset cannot be negative.')
        absolute = (start+offset)*tb
        common = absolute-timeline.origin*timeline.tb
        own = offset*tb
        return {'absolute_time': str(absolute), 'common_relative_time': str(common),
                'audio_independent_zero': str(own), 'independent_reset_error': str(own-common),
                'aligned_source_frame': next((f.frame_id for f in timeline.frames if timeline.seconds(f) == common), None),
                'audio_start_tick': str(start), 'audio_time_base': [tb.numerator, tb.denominator]}
    if operation == 'interval_iou':
        left, right = interval(a['truth'])
        require(type(a['predictions']) is list, 'invalid_predictions', 'Predictions must be a list.')
        values, detail = [], []
        for value in a['predictions']:
            if value is None:
                values.append(None)
                detail.append({'status': 'unknown', 'intersection': None, 'union': None})
            else:
                start, end = interval(value)
                overlap = max(Fraction(0), min(right, end)-max(left, start))
                union = right-left+end-start-overlap
                values.append(str(overlap/union))
                detail.append({'status': 'known', 'intersection': str(overlap), 'union': str(union)})
        unknown = sum(x is None for x in values)
        return {'iou': values, 'submitted_predictions': len(values), 'known_predictions': len(values)-unknown,
                'unknown_predictions': unknown, 'records': detail}
    if operation == 'affine_clock':
        scale, offset = fraction(a['scale']), fraction(a['offset'])
        require(scale > 0, 'invalid_clock_scale', 'Clock mapping must be increasing.')
        require(type(a['local_times']) is list, 'invalid_clock_times', 'Local times must be a list.')
        times = list(map(fraction, a['local_times']))
        return {'common_times': [str(scale*t+offset) for t in times],
                'offset_only_residuals': [str((scale-1)*t) for t in times],
                'offset_only_residual_at_100': str((scale-1)*100), 'scope': 'authored_affine_clock'}
    # The remaining operation is an explicit integer-precision teaching probe.
    origin, p = tick(a['origin_tick']), tick(a['pts_tick'])
    tb = time_base(a['time_base'])
    return {'relative_seconds': str((p-origin)*tb), 'scope': 'authored_numeric_boundary_not_physical_record'}
