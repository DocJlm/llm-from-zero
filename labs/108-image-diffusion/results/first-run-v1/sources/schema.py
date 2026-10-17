"""Strict input contracts for the authored arithmetic lab; no model dependencies."""
import json
import math
import re
from fractions import Fraction
from pathlib import Path

LIMIT = 1024 * 1024


class ContractError(ValueError):
    def __init__(self, code, detail):
        super().__init__(detail)
        self.code = code


def fail(code, detail):
    raise ContractError(code, detail)


def number(value):
    if isinstance(value, bool) or not isinstance(value, (int, float, str)):
        fail('numeric_type', 'Expected a finite number or rational string; booleans are not numbers')
    try:
        if isinstance(value, str):
            if len(value) > 100 or not re.fullmatch(r'-?\d+(?:/\d+|\.\d+)?', value):
                fail('numeric_type', 'Invalid rational syntax')
            result = float(Fraction(value))
        else:
            result = float(value)
    except (ValueError, OverflowError, ZeroDivisionError) as error:
        fail('numeric_type', str(error))
    if not math.isfinite(result):
        fail('numeric_type', 'Nonfinite input')
    return result


def integer(value, low, high, code):
    if type(value) is not int or not low <= value <= high:
        fail(code, f'Expected an integer in [{low}, {high}]')
    return value


def beta(value):
    result = number(value)
    if not 0 < result < 1:
        fail('beta_range', 'beta must be in the open interval (0, 1)')
    return result


def vector(value):
    if not isinstance(value, list) or not 1 <= len(value) <= 512:
        fail('shape', 'Expected a nonempty vector with at most512 scalars')
    return [number(x) for x in value]


def matrix(value):
    if not isinstance(value, list) or not value or not isinstance(value[0], list) or not value[0]:
        fail('shape', 'Expected a nonempty rectangular matrix')
    width = len(value[0])
    if len(value) * width > 512 or any(not isinstance(row, list) or len(row) != width for row in value):
        fail('shape', 'Matrix must be rectangular with at most512 scalars')
    return [[number(x) for x in row] for row in value]


FIELDS = {
    'one_step_moments': ({'x_previous', 'beta'}, set()),
    'forward_path': ({'x0', 'betas', 'noise'}, set()),
    'marginal': ({'x0', 'betas', 't'}, {'path_noise'}),
    'cross_time_covariance': ({'betas', 'times'}, set()),
    'known_x0_posterior': ({'x0', 'xt', 'betas', 't'}, set()),
    'symmetric_binary_posterior': ({'signal_coefficient', 'noise_std', 'observation'}, set()),
    'stationary_gaussian_reverse': ({'xt', 'betas', 't'}, set()),
    'reverse_mean_clip': ({'xt', 'epsilon_prediction', 'betas', 't', 'extra_noise', 'clip_range'}, set()),
    'noise_mse': ({'target', 'prediction'}, set()),
    'discrete_decoder': ({'levels', 'mean', 'std'}, set()),
    'image_forward_display': ({'x0', 'noise', 'beta', 'display_rule'}, set()),
    'noise_loss_weight': ({'betas', 't', 'xt', 'epsilon', 'epsilon_prediction', 'variance_choices', 'clip_denoised'}, set()),
}


def prepare(raw):
    if not isinstance(raw, dict):
        fail('schema', 'Case must be an object')
    op = raw.get('op')
    if not isinstance(op, str) or op not in FIELDS:
        fail('unknown_operation', 'Unsupported operation')
    required, optional = FIELDS[op]
    if not required <= raw.keys() or set(raw) - required - optional - {'id', 'op'}:
        fail('schema', 'Missing or unknown operation fields')
    out = {'op': op}
    if 'betas' in raw:
        values = raw['betas']
        if not isinstance(values, list) or not 2 <= len(values) <= 4096:
            fail('schedule_length', 'Expected2..4096 beta values')
        out['betas'] = [beta(b) for b in values]
    if 'beta' in raw:
        out['beta'] = beta(raw['beta'])
    if 't' in raw:
        lower = 2 if op in ('noise_loss_weight', 'stationary_gaussian_reverse') else 1
        out['t'] = integer(raw['t'], lower, len(out['betas']), 'time_range')
    if op == 'cross_time_covariance':
        if not isinstance(raw['times'], list) or len(raw['times']) != 2:
            fail('time_range', 'Expected two increasing times')
        s, t = [integer(x, 1, len(out['betas']), 'time_range') for x in raw['times']]
        if s >= t:
            fail('time_range', 'Expected s<t')
        out['times'] = [s, t]
    for key in ('x_previous', 'xt', 'epsilon', 'epsilon_prediction', 'extra_noise', 'signal_coefficient', 'observation', 'mean'):
        if key in raw:
            out[key] = number(raw[key])
    if op != 'image_forward_display' and 'x0' in raw:
        out['x0'] = number(raw['x0'])
    for key in ('noise_std', 'std'):
        if key in raw:
            out[key] = number(raw[key])
            if out[key] <= 0:
                fail('std_range', 'Standard deviation must be positive')
    if op == 'forward_path':
        out['noise'] = vector(raw['noise'])
        if len(out['noise']) != len(out['betas']):
            fail('shape', 'One noise value is required per step')
    if op == 'marginal' and 'path_noise' in raw:
        out['path_noise'] = vector(raw['path_noise'])
        if len(out['path_noise']) != out['t']:
            fail('shape', 'Path noise length must equal t')
    if op in ('noise_mse', 'image_forward_display'):
        a, b = ('target', 'prediction') if op == 'noise_mse' else ('x0', 'noise')
        out[a], out[b] = matrix(raw[a]), matrix(raw[b])
        if (len(out[a]), len(out[a][0])) != (len(out[b]), len(out[b][0])):
            fail('shape', 'Matrices must have identical shapes')
    if op == 'image_forward_display':
        if raw['display_rule'] != 'clip_rescale_floor':
            fail('schema', 'Unsupported display rule')
        out['display_rule'] = raw['display_rule']
    if op == 'discrete_decoder':
        out['levels'] = integer(raw['levels'], 256, 256, 'schema')
    if op == 'reverse_mean_clip':
        out['clip_range'] = vector(raw['clip_range'])
        if len(out['clip_range']) != 2 or out['clip_range'][0] >= out['clip_range'][1]:
            fail('schema', 'Expected increasing clip bounds')
    if op == 'noise_loss_weight':
        if raw['clip_denoised'] is not False:
            fail('schema', 'The linear weighting comparison requires clip_denoised=false')
        choices = raw['variance_choices']
        if not isinstance(choices, list) or not choices or any(x not in ('posterior', 'beta') for x in choices) or len(set(choices)) != len(choices):
            fail('schema', 'Unsupported variance choices')
        out['variance_choices'] = list(choices)
        out['clip_denoised'] = False
    return out


def strict_load(path):
    with Path(path).open('rb') as stream:
        data = stream.read(LIMIT + 1)
    if len(data) > LIMIT:
        fail('input_size', 'File exceeds1MiB')
    def pairs(items):
        result = {}
        for key, value in items:
            if key in result:
                fail('json_duplicate_key', f'Duplicate key {key}')
            result[key] = value
        return result
    result = json.loads(data.decode('utf-8'), object_pairs_hook=pairs,
                        parse_constant=lambda x: fail('json_nonfinite', f'Invalid JSON constant {x}'))
    def finite_tree(x):
        if isinstance(x, float) and not math.isfinite(x):
            fail('json_nonfinite', 'Numeric value exceeds finite range')
        if isinstance(x, dict):
            for value in x.values(): finite_tree(value)
        if isinstance(x, list):
            for value in x: finite_tree(value)
    finite_tree(result)
    return data, result
