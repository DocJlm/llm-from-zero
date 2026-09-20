"""Small CPU SSD mechanisms. No convolution, gate, norm, or upstream imports."""
from dataclasses import dataclass
import hashlib
import json
import torch

CORE_VERSION = 'lab51-ssd-direct-products-v1'


@dataclass
class Cache:
    values: torch.Tensor  # batch, head, value, state
    current_doc: list
    seen_docs: list
    counts: list
    cursor: int = 0
    parameter_fingerprint: str = ''
    input_fingerprint: str = ''

    def copy(self):
        return Cache(self.values.clone(), list(self.current_doc),
                     [list(x) for x in self.seen_docs], list(self.counts), self.cursor,
                     self.parameter_fingerprint, self.input_fingerprint)


def parameter_fingerprint(write_gain):
    return hashlib.sha256(write_gain.detach().contiguous().numpy().tobytes()).hexdigest()


def input_fingerprint(X, a, B, C, initial_state, doc, valid, initial_doc):
    h = hashlib.sha256()
    for tensor in (X, a, B, C, initial_state):
        h.update(str(tuple(tensor.shape)).encode('ascii'))
        h.update(tensor.detach().contiguous().numpy().tobytes())
    h.update(json.dumps([doc,valid,initial_doc],separators=(',',':')).encode('utf-8'))
    return h.hexdigest()


def tensors(fixture, requires_grad=False):
    keys = ('X', 'a', 'B', 'C', 'initial_state')
    result = {k: torch.tensor(fixture[k], dtype=torch.float64, requires_grad=requires_grad) for k in keys}
    result['write_gain'] = torch.tensor(fixture['parameters']['write_gain'], dtype=torch.float64,
                                        requires_grad=requires_grad)
    return result


def initial_cache(initial_state, initial_doc):
    return Cache(initial_state.clone(), list(initial_doc), [[d] for d in initial_doc],
                 [0] * len(initial_doc), 0)


def _prepare(X, a, B, C, write_gain, initial_state, doc, valid, initial_doc, cache, end):
    if X.ndim != 4:
        raise ValueError('X must be batch,time,head,value')
    batch, length, heads, width = X.shape
    if min(batch, heads, width) <= 0 or B.ndim != 4 or B.shape[-1] <= 0:
        raise ValueError('batch/head/value/state dimensions must be positive')
    n = B.shape[-1]
    shapes = [(a, (batch, length, heads)), (B, (batch, length, heads, n)),
              (C, (batch, length, heads, n)), (write_gain, (heads, n)),
              (initial_state, (batch, heads, width, n))]
    for t, shape in [(X, X.shape)] + shapes:
        if tuple(t.shape) != tuple(shape) or t.dtype != torch.float64 or t.device.type != 'cpu':
            raise ValueError('shape or CPU/float64 contract mismatch')
        if not torch.isfinite(t).all():
            raise ValueError('all numerical inputs must be finite')
    if ((a < 0) | (a > 1)).any():
        raise ValueError('discrete a must be in [0,1]')
    if len(doc) != batch or len(valid) != batch or len(initial_doc) != batch:
        raise ValueError('metadata batch mismatch')
    for b in range(batch):
        if type(initial_doc[b]) is not int or initial_doc[b] < 0:
            raise ValueError('initial_doc must be a nonnegative integer')
        if len(doc[b]) != length or len(valid[b]) != length:
            raise ValueError('metadata length mismatch')
        seen, current, first = {initial_doc[b]}, initial_doc[b], True
        for d, active in zip(doc[b], valid[b]):
            if type(active) is not bool or type(d) is not int:
                raise ValueError('doc/valid must have integer/bool elements')
            if not active:
                if d != -1:
                    raise ValueError('padding doc must be -1')
                continue
            if d < 0 or (first and d != initial_doc[b]):
                raise ValueError('first valid document must match initial state identity')
            first = False
            if d != current:
                if d in seen:
                    raise ValueError('a closed document cannot reappear')
                seen.add(d)
                current = d
    out = initial_cache(initial_state, initial_doc) if cache is None else cache.copy()
    if tuple(out.values.shape) != (batch, heads, width, n) or not torch.isfinite(out.values).all():
        raise ValueError('cache shape/finiteness mismatch')
    if out.values.dtype != torch.float64 or out.values.device.type != 'cpu':
        raise ValueError('cache dtype/device mismatch')
    stop = length if end is None else end
    if type(out.cursor) is not int or type(stop) is not int or not 0 <= out.cursor <= stop <= length:
        raise ValueError('invalid physical cursor or end')
    fingerprint = parameter_fingerprint(write_gain)
    data_fingerprint = input_fingerprint(X,a,B,C,initial_state,doc,valid,initial_doc)
    if cache is None:
        out.parameter_fingerprint = fingerprint
        out.input_fingerprint = data_fingerprint
    elif out.parameter_fingerprint != fingerprint:
        raise ValueError('cached state was produced with different parameters')
    elif out.input_fingerprint != data_fingerprint:
        raise ValueError('cached state belongs to a different complete input fixture')
    expected_docs = list(initial_doc)
    expected_seen, expected_counts = [[d] for d in initial_doc], [0]*batch
    for b in range(batch):
        for t in range(out.cursor):
            if valid[b][t]:
                d = doc[b][t]
                if d != expected_docs[b]:
                    expected_docs[b] = d
                    expected_seen[b].append(d)
                    expected_counts[b] = 0
                expected_counts[b] += 1
    if (out.current_doc != expected_docs or out.seen_docs != expected_seen or out.counts != expected_counts
            or any(type(z) is not int for z in out.current_doc + out.counts)
            or any(type(z) is not int for group in out.seen_docs for z in group)):
        raise ValueError('cache metadata does not match the processed prefix')
    return out, stop


def _doc_entry(cache, b, d, state):
    if d != cache.current_doc[b]:
        if d in cache.seen_docs[b]:
            raise ValueError('closed document in cache')
        cache.seen_docs[b].append(d)
        cache.current_doc[b] = d
        cache.counts[b] = 0
        state = state * 0
    return state


def _segments(doc_row, valid_row, start, stop):
    segments = []
    for t in range(start, stop):
        if valid_row[t]:
            if not segments or segments[-1][0] != doc_row[t]:
                segments.append((doc_row[t], []))
            segments[-1][1].append(t)
    return segments


def _stack_outputs(rows, X, count):
    if count == 0:
        return X[:, :0]
    return torch.stack([torch.stack(row) for row in rows])


def run_recurrent(X, a, B, C, write_gain, initial_state, doc, valid, initial_doc,
                  chunk_plan=None, cache=None, end=None):
    out, stop = _prepare(X, a, B, C, write_gain, initial_state, doc, valid, initial_doc, cache, end)
    start, states, rows = out.cursor, [], []
    for b in range(X.shape[0]):
        state, row = out.values[b], []
        for t in range(start, stop):
            if not valid[b][t]:
                row.append(torch.zeros_like(X[b, t]))
                continue
            state = _doc_entry(out, b, doc[b][t], state)
            written = X[b, t, :, :, None] * (B[b, t] * write_gain)[:, None, :]
            state = a[b, t, :, None, None] * state + written
            row.append((state * C[b, t, :, None, :]).sum(-1))
            out.counts[b] += 1
        states.append(state)
        rows.append(row)
    out.values, out.cursor = torch.stack(states), stop
    return _stack_outputs(rows, X, stop-start), out


def run_dense(X, a, B, C, write_gain, initial_state, doc, valid, initial_doc,
              chunk_plan=None, cache=None, end=None):
    """Expanded causal formula, including an independent expanded final state."""
    out, stop = _prepare(X, a, B, C, write_gain, initial_state, doc, valid, initial_doc, cache, end)
    start, states, rows = out.cursor, [], []
    ones = torch.ones(X.shape[2], dtype=X.dtype)
    for b in range(X.shape[0]):
        state = out.values[b]
        row = [torch.zeros_like(X[b, t]) for t in range(start, stop)]
        for d, positions in _segments(doc[b], valid[b], start, stop):
            state = _doc_entry(out, b, d, state)
            entering = state
            for i, t in enumerate(positions):
                decay = a[b, positions[:i+1]].prod(0)
                y = (entering * C[b, t, :, None, :]).sum(-1) * decay[:, None]
                for j in range(i+1):
                    s = positions[j]
                    propagation = a[b, positions[j+1:i+1]].prod(0) if j < i else ones
                    weight = (C[b, t] * B[b, s] * write_gain).sum(-1) * propagation
                    y = y + weight[:, None] * X[b, s]
                row[t-start] = y
            state = entering * a[b, positions].prod(0)[:, None, None]
            for j, s in enumerate(positions):
                propagation = a[b, positions[j+1:]].prod(0) if j+1 < len(positions) else ones
                term = X[b, s, :, :, None] * (B[b, s] * write_gain)[:, None, :]
                state = state + term * propagation[:, None, None]
            out.counts[b] += len(positions)
        states.append(state)
        rows.append(row)
    out.values, out.cursor = torch.stack(states), stop
    return _stack_outputs(rows, X, stop-start), out


def run_chunked(X, a, B, C, write_gain, initial_state, doc, valid, initial_doc,
                chunk_plan=None, cache=None, end=None):
    """Intra-chunk matrices, summaries, linear state passing, boundary readout."""
    out, stop = _prepare(X, a, B, C, write_gain, initial_state, doc, valid, initial_doc, cache, end)
    start = out.cursor
    plan = [stop-start] if chunk_plan is None else chunk_plan
    if any(type(v) is not int or v < 0 for v in plan) or sum(plan) != stop-start:
        raise ValueError('chunk lengths must be nonnegative and sum to processed length')
    rows, states = [], []
    H = X.shape[2]
    ones = torch.ones(H, dtype=X.dtype)
    zeros = torch.zeros(H, dtype=X.dtype)
    for b in range(X.shape[0]):
        state = out.values[b]
        row = [torch.zeros_like(X[b, t]) for t in range(start, stop)]
        left = start
        for length in plan:
            right = left + length
            for d, positions in _segments(doc[b], valid[b], left, right):
                state = _doc_entry(out, b, d, state)
                xp, bp, cp, ap = X[b, positions], B[b, positions]*write_gain, C[b, positions], a[b, positions]
                size = len(positions)
                mask_rows = []
                for i in range(size):
                    mask_rows.append(torch.stack([
                        zeros if j > i else (ones if j == i else ap[j+1:i+1].prod(0))
                        for j in range(size)], dim=-1))
                decay_mask = torch.stack(mask_rows, dim=1)  # H,i,j
                matrix = torch.einsum('ihn,jhn->hij', cp, bp) * decay_mask
                inside = torch.einsum('hij,jhp->ihp', matrix, xp)
                entry_decay = torch.stack([ap[:i+1].prod(0) for i in range(size)])
                outside = torch.einsum('hpn,ihn->ihp', state, cp) * entry_decay[:, :, None]
                for i, t in enumerate(positions):
                    row[t-start] = inside[i] + outside[i]
                end_decay = torch.stack([ap[i+1:].prod(0) if i+1<size else ones for i in range(size)])
                summary = torch.einsum('ihp,ihn,ih->hpn', xp, bp, end_decay)
                state = state * ap.prod(0)[:, None, None] + summary
                out.counts[b] += size
            left = right
        rows.append(row)
        states.append(state)
    out.values, out.cursor = torch.stack(states), stop
    return _stack_outputs(rows, X, stop-start), out


def objective(Y, valid, start=0):
    b, length, heads, width = Y.shape
    mask = torch.tensor([v[start:start+length] for v in valid], dtype=torch.bool)
    count = int(mask.sum())
    if not count:
        raise ValueError('mean objective requires at least one valid position')
    target = torch.tensor([[[[(1+2*i-(start+t)+h-2*p)/10 for p in range(width)]
                            for h in range(heads)] for t in range(length)] for i in range(b)], dtype=Y.dtype)
    return 0.5 * ((Y-target).square() * mask[:, :, None, None]).sum() / (count*heads*width)
