"""Original NumPy alignment calculations. No files, reference answers or models."""
import json
import math
import numpy as np

OBJECTIVES = {'retrieval', 'clip_single', 'clip_mass', 'clip_mean', 'sigmoid'}


class Rejected(ValueError):
    def __init__(self, code, message):
        super().__init__(message)
        self.code = code


def require(condition, code, message):
    if not condition:
        raise Rejected(code, message)


def strict_json(raw):
    def pairs(items):
        out = {}
        for key, value in items:
            require(key not in out, 'duplicate_key', f'duplicate JSON key: {key}')
            out[key] = value
        return out

    def constant(value):
        raise Rejected('nonfinite_json', f'non-standard JSON number: {value}')

    try:
        return json.loads(raw.decode('utf-8'), object_pairs_hook=pairs,
                          parse_constant=constant)
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise Rejected('invalid_json', str(exc)) from exc


def finite_number(x):
    if type(x) not in (int, float):
        return False
    try:
        return math.isfinite(float(x))
    except OverflowError:
        return False


def validate(document, params):
    require(isinstance(params, dict) and set(params) == {'objective', 'scale', 'bias', 'block_shape'},
            'invalid_case', 'only four calculation parameters are accepted')
    kind = params['objective']
    require(type(kind) is str and kind in OBJECTIVES, 'invalid_case', 'unknown objective')
    require(finite_number(params['scale']) and 0 < params['scale'] <= 1000,
            'invalid_case', 'scale must be finite and in (0,1000]')
    require(finite_number(params['bias']) and abs(params['bias']) <= 1000,
            'invalid_case', 'bias must be finite with absolute value <=1000')
    block = params['block_shape']
    require(type(block) is list and len(block) == 2 and
            all(type(x) is int and 1 <= x <= 16 for x in block),
            'invalid_case', 'block_shape must contain two integers in [1,16]')
    keys = {'schema_version', 'images', 'texts', 'positives', 'ignored_pairs'}
    require(type(document) is dict and set(document) == keys, 'invalid_document', 'invalid document fields')
    require(type(document['schema_version']) is int and document['schema_version'] == 1,
            'invalid_document', 'schema_version must be integer 1')
    towers, all_ids, width = [], [], None
    for key in ['images', 'texts']:
        items = document[key]
        require(type(items) is list and 1 <= len(items) <= 16, 'invalid_shape', 'tower rows must be in [1,16]')
        values, ids = [], []
        for item in items:
            require(type(item) is dict and set(item) == {'id', 'vector'}, 'invalid_document', 'invalid vector object fields')
            name, vector = item['id'], item['vector']
            require(type(name) is str and len(name) > 0, 'invalid_id', 'IDs must be nonempty strings')
            require(name not in ids, 'duplicate_id', f'duplicate {key} ID: {name}')
            ids.append(name)
            require(type(vector) is list and 1 <= len(vector) <= 16,
                    'invalid_shape', 'vector width must be in [1,16]')
            if width is None:
                width = len(vector)
            require(len(vector) == width, 'invalid_shape', 'all vector widths must match')
            for value in vector:
                require(finite_number(value), 'invalid_number', 'vector components must be finite real numbers, excluding bool')
                require(abs(value) <= 1e300, 'number_range', 'vector component outside declared range')
            values.append(vector)
        towers.append(np.asarray(values, dtype=np.float64))
        all_ids.append(ids)
    relations = []
    for key in ['positives', 'ignored_pairs']:
        entries = document[key]
        require(type(entries) is list, 'invalid_relation', 'relation must be a list')
        found = set()
        for pair in entries:
            require(type(pair) is list and len(pair) == 2 and all(type(x) is str for x in pair),
                    'invalid_relation', 'relation entries must be string ID pairs')
            require(pair[0] in all_ids[0] and pair[1] in all_ids[1],
                    'invalid_relation', 'relation references an absent ID')
            require(tuple(pair) not in found, 'duplicate_relation', 'duplicate relation entry')
            found.add(tuple(pair))
        relations.append(found)
    require(not relations[0] & relations[1], 'relation_overlap', 'positive pair cannot be ignored')
    positive, ignored = [np.asarray([[(a, b) in rel for b in all_ids[1]] for a in all_ids[0]], dtype=bool)
                         for rel in relations]
    valid = ~ignored
    require(valid.any(axis=1).all() and valid.any(axis=0).all(),
            'empty_candidates', 'each row and column needs a valid candidate')
    return towers, all_ids, positive, ignored, valid


def normalize(values):
    peak = np.max(np.abs(values), axis=1, keepdims=True)
    require(np.all(peak > 0), 'norm_too_small', 'zero vector has no direction')
    norms = peak * np.sqrt(np.sum((values / peak) ** 2, axis=1, keepdims=True))
    require(np.all(norms >= 1e-12), 'norm_too_small', 'vector norm below 1e-12')
    return norms[:, 0], values / norms


def sigmoid(scores):
    e = np.exp(-np.abs(scores))
    return np.where(scores >= 0, 1 / (1 + e), e / (1 + e))


def partial_lse(scores, mask, axis):
    """Empty local slices have state (-inf,0); no invalid subtraction occurs."""
    xs, ms = (scores, mask) if axis == 1 else (scores.T, mask.T)
    peaks = np.full(len(xs), -np.inf)
    sums = np.zeros(len(xs))
    for k, (row, allowed) in enumerate(zip(xs, ms)):
        entries = row[allowed]
        if entries.size:
            peaks[k] = entries.max()
            sums[k] = np.exp(entries - peaks[k]).sum()
    return peaks, sums


def finish_lse(state):
    peaks, sums = state
    result = np.full_like(peaks, -np.inf)
    active = sums > 0
    result[active] = peaks[active] + np.log(sums[active])
    return result


def merge_lse(old, new):
    old_peak, old_sum = old
    new_peak, new_sum = new
    peak = np.maximum(old_peak, new_peak)
    total = np.zeros_like(peak)
    active = old_sum > 0
    total[active] += old_sum[active] * np.exp(old_peak[active] - peak[active])
    active = new_sum > 0
    total[active] += new_sum[active] * np.exp(new_peak[active] - peak[active])
    return peak, total


def probability(scores, mask, denominator, axis):
    delta = scores - (denominator[:, None] if axis == 1 else denominator[None, :])
    result = np.zeros_like(scores)
    result[mask] = np.exp(delta[mask])
    return result


def score_full(u, v, ni, nt, ids, positive, ignored, valid, params):
    cosine = u @ v.T
    scores = params['scale'] * cosine + params['bias']
    rl = finish_lse(partial_lse(scores, valid, 1))
    cl = finish_lse(partial_lse(scores, valid, 0))
    return dict(image_ids=ids[0], text_ids=ids[1], shape=list(scores.shape),
                image_norms=ni, text_norms=nt, image_unit=u, text_unit=v,
                positive=positive, ignored=ignored, valid=valid, cosine=cosine, logits=scores,
                row_lse=rl, column_lse=cl,
                row_probability=probability(scores, valid, rl, 1),
                column_probability=probability(scores, valid, cl, 0),
                sigmoid_probability=sigmoid(scores), loss=None, gradient=None, objective_detail=None)


def objective_preconditions(kind, positive):
    if kind.startswith('clip_'):
        m, n = positive.shape
        if kind == 'clip_single':
            require(m == n and np.all(positive.sum(axis=1) == 1) and np.all(positive.sum(axis=0) == 1),
                    'single_positive_required', 'clip_single requires a square one-positive-per-axis relation')
        require(positive.any(axis=1).all() and positive.any(axis=0).all(),
                'positive_coverage', 'each contrastive row and column needs a positive')


def chain_gradient(g, cosine, u, v, ni, nt, alpha):
    gu, gv = alpha * (g @ v), alpha * (g.T @ u)
    gi = (gu - u * np.sum(u * gu, axis=1, keepdims=True)) / ni[:, None]
    gt = (gv - v * np.sum(v * gv, axis=1, keepdims=True)) / nt[:, None]
    da = np.sum(g * cosine)
    return dict(logits=g, scale=da, log_scale=alpha * da, bias=g.sum(),
                image_raw=gi, text_raw=gt, image_unit=gu, text_unit=gv)


def objective_full(out, params):
    kind = params['objective']
    if kind == 'retrieval':
        return out
    s, p, valid = out['logits'], out['positive'], out['valid']
    m, n = s.shape
    if kind == 'sigmoid':
        raw = np.where(valid, np.logaddexp(0.0, -(2 * p.astype(float) - 1) * s), 0.0)
        contributions = raw / m
        g = np.where(valid, (out['sigmoid_probability'] - p) / m, 0.0)
        detail = dict(pair_losses=raw, pair_loss_contribution=contributions, denominator=m)
        loss = contributions.sum()
    else:
        rc, cc = p.sum(axis=1), p.sum(axis=0)
        if kind == 'clip_mass':
            rp, cp = finish_lse(partial_lse(s, p, 1)), finish_lse(partial_lse(s, p, 0))
            qr, qc = probability(s, p, rp, 1), probability(s, p, cp, 0)
            row_loss, col_loss = out['row_lse'] - rp, out['column_lse'] - cp
            contributions = qr * row_loss[:, None] / (2 * m) + qc * col_loss[None, :] / (2 * n)
        else:
            qr, qc = p / rc[:, None], p / cc[None, :]
            row_loss = out['row_lse'] - (s * p).sum(axis=1) / rc
            col_loss = out['column_lse'] - (s * p).sum(axis=0) / cc
            contributions = qr * (out['row_lse'][:, None] - s) / (2 * m) + qc * (out['column_lse'][None, :] - s) / (2 * n)
        loss = (row_loss.mean() + col_loss.mean()) / 2
        g = (out['row_probability'] - qr) / (2 * m) + (out['column_probability'] - qc) / (2 * n)
        detail = dict(row_losses=row_loss, column_losses=col_loss, row_target=qr,
                      column_target=qc, pair_loss_contribution=contributions)
    out['loss'], out['objective_detail'] = loss, detail
    out['gradient'] = chain_gradient(g, out['cosine'], out['image_unit'], out['text_unit'],
                                     out['image_norms'], out['text_norms'], params['scale'])
    return out


def calculate_blocks(u, v, ni, nt, ids, positive, ignored, valid, params):
    """Recompute block scores twice; never receives full-path logits or loss."""
    m, n = len(u), len(v)
    bh, bw = params['block_shape']
    ranges = [(i, min(m, i+bh), j, min(n, j+bw)) for i in range(0, m, bh) for j in range(0, n, bw)]
    state = {key: (np.full(size, -np.inf), np.zeros(size))
             for key, size in [('row', m), ('column', n), ('row_positive', m), ('column_positive', n)]}
    positive_row_sum, positive_column_sum = np.zeros(m), np.zeros(n)
    positive_row_count, positive_column_count = np.zeros(m, dtype=int), np.zeros(n, dtype=int)
    records = []
    alpha, beta, kind = params['scale'], params['bias'], params['objective']
    for i, ie, j, je in ranges:
        s = alpha * (u[i:ie] @ v[j:je].T) + beta
        vm, pm = valid[i:ie, j:je], positive[i:ie, j:je]
        local = {}
        for key, mask, axis, span in [('row', vm, 1, slice(i, ie)), ('column', vm, 0, slice(j, je)),
                                      ('row_positive', pm, 1, slice(i, ie)), ('column_positive', pm, 0, slice(j, je))]:
            part = partial_lse(s, mask, axis)
            old = (state[key][0][span], state[key][1][span])
            merged = merge_lse(old, part)
            state[key][0][span], state[key][1][span] = merged
            local[key] = finish_lse(part)
        positive_row_sum[i:ie] += (s * pm).sum(axis=1)
        positive_column_sum[j:je] += (s * pm).sum(axis=0)
        positive_row_count[i:ie] += pm.sum(axis=1)
        positive_column_count[j:je] += pm.sum(axis=0)
        records.append(dict(row_range=[i, ie], column_range=[j, je], image_ids=ids[0][i:ie], text_ids=ids[1][j:je],
                            pairs=(ie-i)*(je-j), positives=int(pm.sum()), ignored=int(ignored[i:ie, j:je].sum()), valid=int(vm.sum()),
                            row_local_lse=[float(x) if np.isfinite(x) else None for x in local['row']],
                            column_local_lse=[float(x) if np.isfinite(x) else None for x in local['column']]))
    rl, cl = finish_lse(state['row']), finish_lse(state['column'])
    rpl, cpl = finish_lse(state['row_positive']), finish_lse(state['column_positive'])
    row_loss = col_loss = None
    if kind.startswith('clip_'):
        row_loss = rl - (rpl if kind == 'clip_mass' else positive_row_sum / positive_row_count)
        col_loss = cl - (cpl if kind == 'clip_mass' else positive_column_sum / positive_column_count)
    outputs = {key: np.zeros((m, n)) for key in ['cosine', 'logits', 'row_probability', 'column_probability', 'sigmoid_probability']}
    g, qr_all, qc_all, pair_loss, raw_loss = [np.zeros((m, n)) for _ in range(5)]
    coverage = np.zeros((m, n), dtype=int)
    total_loss = 0.0
    for record, (i, ie, j, je) in zip(records, ranges):
        cs = u[i:ie] @ v[j:je].T
        s = alpha * cs + beta
        vm, pm = valid[i:ie, j:je], positive[i:ie, j:je]
        pr, pc, ps = probability(s, vm, rl[i:ie], 1), probability(s, vm, cl[j:je], 0), sigmoid(s)
        for key, array in [('cosine', cs), ('logits', s), ('row_probability', pr), ('column_probability', pc), ('sigmoid_probability', ps)]:
            outputs[key][i:ie, j:je] = array
        coverage[i:ie, j:je] += 1
        if kind == 'retrieval':
            record.update(loss_contribution=None, logit_gradient=None)
            continue
        if kind == 'sigmoid':
            raw = np.where(vm, np.logaddexp(0.0, -(2 * pm.astype(float)-1) * s), 0.0)
            part_loss = raw / m
            part_g = np.where(vm, (ps-pm) / m, 0.0)
            raw_loss[i:ie, j:je] = raw
        else:
            if kind == 'clip_mass':
                qr, qc = probability(s, pm, rpl[i:ie], 1), probability(s, pm, cpl[j:je], 0)
                part_loss = qr * row_loss[i:ie, None] / (2*m) + qc * col_loss[None, j:je] / (2*n)
            else:
                qr, qc = pm / positive_row_count[i:ie, None], pm / positive_column_count[None, j:je]
                part_loss = qr * (rl[i:ie, None]-s) / (2*m) + qc * (cl[None, j:je]-s) / (2*n)
            qr_all[i:ie, j:je], qc_all[i:ie, j:je] = qr, qc
            part_g = (pr-qr)/(2*m) + (pc-qc)/(2*n)
        g[i:ie, j:je] += part_g
        pair_loss[i:ie, j:je] = part_loss
        value = float(part_loss.sum())
        total_loss += value
        record.update(loss_contribution=value, logit_gradient=part_g.copy())
    out = dict(image_ids=ids[0], text_ids=ids[1], shape=[m, n], image_norms=ni, text_norms=nt,
               image_unit=u, text_unit=v, positive=positive, ignored=ignored, valid=valid,
               row_lse=rl, column_lse=cl, **outputs, loss=None, gradient=None, objective_detail=None,
               blocks=records, coverage=coverage)
    if kind != 'retrieval':
        out['loss'] = total_loss
        out['gradient'] = chain_gradient(g, outputs['cosine'], u, v, ni, nt, alpha)
        if kind == 'sigmoid':
            out['objective_detail'] = dict(pair_losses=raw_loss, pair_loss_contribution=pair_loss, denominator=m)
        else:
            out['objective_detail'] = dict(row_losses=row_loss, column_losses=col_loss, row_target=qr_all,
                                           column_target=qc_all, pair_loss_contribution=pair_loss)
    execution = dict(method='two_pass_block_scores_with_online_lse', blocks=len(ranges),
                     score_blocks_pass1=len(ranges), score_blocks_pass2=len(ranges),
                     full_path_matrices_received=False,
                     peak_score_block_shape=[min(bh, m), min(bw, n)],
                     note='Global softmax probabilities are diagnostic for sigmoid; its loss terms remain pairwise. Full trace retained, no peak-memory benchmark.')
    return out, execution


def serializable(value):
    if isinstance(value, np.ndarray):
        return value.tolist()
    if isinstance(value, np.generic):
        return value.item()
    if isinstance(value, dict):
        return {k: serializable(v) for k, v in value.items()}
    if isinstance(value, list):
        return [serializable(v) for v in value]
    return value


def process(raw, params):
    """Only raw source bytes and four parameters enter the calculator."""
    history = []
    stage = 'decode'
    def enter(name):
        nonlocal stage
        stage = name
        history.append(name)
    try:
        with np.errstate(over='raise', invalid='raise', divide='raise', under='ignore'):
            enter('decode')
            document = strict_json(raw)
            enter('validate')
            towers, ids, positive, ignored, valid = validate(document, params)
            enter('normalize')
            ni, u = normalize(towers[0]); nt, v = normalize(towers[1])
            enter('score')
            full = score_full(u, v, ni, nt, ids, positive, ignored, valid, params)
            enter('objective')
            objective_preconditions(params['objective'], positive)
            full = objective_full(full, params)
            enter('block')
            blocked, execution = calculate_blocks(u, v, ni, nt, ids, positive, ignored, valid, params)
            enter('complete')
            result = serializable(dict(status='complete', stage=stage, history=history,
                                       full=full, blocked=blocked, block_execution=execution))
            json.dumps(result, allow_nan=False)
            return result
    except Rejected as exc:
        return dict(status='rejected', stage=stage, history=history, error=exc.code, message=str(exc))
    except Exception as exc:  # Unexpected failures remain distinct evidence.
        return dict(status='error', stage=stage, history=history,
                    error=type(exc).__name__, message=str(exc))
