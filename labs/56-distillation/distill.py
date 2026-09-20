"""Original two-step prefix predictor and explicit distillation objectives."""
from dataclasses import dataclass, asdict
from hashlib import sha256
import json
import math
from pathlib import Path
import torch

HERE = Path(__file__).resolve().parent
FIXTURE_SHA = '19f926edf08d1e3e83c58ad4511c351764819db0c293ed08d04cb276a3d15dc8'
BRANCHES = ('hard_teacher_mode', 'fixed_forward_KL_T1', 'fixed_soft_CE_T2_scaled',
            'expected_stop_forward_KL', 'expected_full_forward_KL', 'sampled_stop_forward_KL')
DIAGNOSTICS = ('fixed_CE_T1', 'fixed_CE_T2_unscaled', 'expected_full_CE', 'expected_stop_CE')


def digest(value):
    return sha256(json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()).hexdigest()


def load_fixture():
    raw = (HERE / 'fixture.json').read_bytes()
    if sha256(raw).hexdigest() != FIXTURE_SHA:
        raise ValueError('Approved fixture identity differs')
    return json.loads(raw)


def initial_parameters(fixture=None):
    fixture = load_fixture() if fixture is None else fixture
    if fixture != load_fixture():
        raise ValueError('Fixture schema, vocabulary order, data or configuration differs')
    return {p['name']: torch.nn.Parameter(torch.tensor(p['row_major_values'], dtype=torch.float64)
                                         .reshape(p['shape']))
            for p in fixture['initialization']['ordered_parameters']}


def features(fixture=None):
    f = load_fixture() if fixture is None else fixture
    return torch.tensor(f['features'], dtype=torch.float64, requires_grad=True)


def validate_parameters(parameters):
    shapes = {'W_in': (5, 4), 'b_hidden': (4,), 'W_out': (4, 2), 'b_out': (2,)}
    if set(parameters) != set(shapes):
        raise ValueError('Parameter names differ')
    for name, shape in shapes.items():
        t = parameters[name]
        if t.shape != shape or t.dtype != torch.float64 or t.device.type != 'cpu' or not torch.isfinite(t).all():
            raise ValueError(f'Invalid parameter {name}')


def predict(parameters, x):
    validate_parameters(parameters)
    if x.shape != (6, 5) or x.dtype != torch.float64 or x.device.type != 'cpu' or not torch.isfinite(x).all():
        raise ValueError('Expected finite float64 CPU features [6,5]')
    h = torch.tanh(x @ parameters['W_in'] + parameters['b_hidden'])
    return h, h @ parameters['W_out'] + parameters['b_out']


def teacher_targets(table, temperature=1.):
    if isinstance(temperature, bool) or not isinstance(temperature, (int, float)) or not math.isfinite(temperature) or temperature <= 0:
        raise ValueError('Temperature must be positive and finite')
    if table.shape != (6, 2) or table.dtype != torch.float64 or table.device.type != 'cpu' or table.requires_grad:
        raise ValueError('Expected fixed float64 CPU teacher [6,2]')
    if not torch.isfinite(table).all() or not (table > 0).all() or not torch.allclose(table.sum(-1), torch.ones(6, dtype=torch.float64), atol=1e-14, rtol=0):
        raise ValueError('Teacher probabilities must be positive and normalized')
    return (table.log() / temperature).softmax(-1)


def parameter_values(parameters):
    return {name: tensor.detach().reshape(-1).tolist() for name, tensor in parameters.items()}


@dataclass(frozen=True)
class Measure:
    root_A: tuple
    trajectories: tuple
    visits: tuple
    base_probabilities: tuple
    base_parameter_sha: str
    base_features_sha: str
    fixture_sha: str


def prepare_measure(parameters, x, fixture):
    if fixture != load_fixture():
        raise ValueError('Measure fixture identity differs')
    with torch.no_grad():
        probabilities = predict(parameters, x)[1].softmax(-1).tolist()
    tapes = fixture['sampler']['uniform_tapes']
    trajectories, visits = [], [0] * 6
    for prompt in range(2):
        if len(tapes[prompt]) != 3:
            raise ValueError('Expected exactly three tapes per prompt')
        for tape in tapes[prompt]:
            if len(tape) != 2 or any(not math.isfinite(u) or not 0 <= u < 1 for u in tape):
                raise ValueError('Invalid uniform tape')
            root = 3 * prompt
            first = 0 if tape[0] < probabilities[root][0] else 1
            following = root + 1 + first
            second = 0 if tape[1] < probabilities[following][0] else 1
            trajectories.append((prompt, first, second))
            visits[root] += 1
            visits[following] += 1
    return Measure(tuple(probabilities[3 * p][0] for p in range(2)), tuple(trajectories),
                   tuple(visits), tuple(tuple(row) for row in probabilities),
                   digest(parameter_values(parameters)), digest(x.detach().tolist()), FIXTURE_SHA)


def validate_measure(measure):
    if not isinstance(measure, Measure) or measure.fixture_sha != FIXTURE_SHA:
        raise ValueError('Measure type/fixture identity differs')
    if len(measure.root_A) != 2 or len(measure.visits) != 6 or len(measure.trajectories) != 6:
        raise ValueError('Measure shape differs')
    if any(not math.isfinite(q) or not 0 < q < 1 for q in measure.root_A):
        raise ValueError('Invalid expected state weights')
    if any(isinstance(c, bool) or not isinstance(c, int) or c < 0 for c in measure.visits) or sum(measure.visits) != 12:
        raise ValueError('Invalid visit counts')
    counts = [0] * 6
    for prompt, first, second in measure.trajectories:
        if prompt not in (0, 1) or first not in (0, 1) or second not in (0, 1):
            raise ValueError('Out-of-domain two-step trajectory')
        counts[3 * prompt] += 1
        counts[3 * prompt + 1 + first] += 1
    if tuple(counts) != measure.visits or counts[0] != 3 or counts[3] != 3:
        raise ValueError('Trajectory count differs from visit measure')
    if len(measure.base_probabilities) != 6 or any(len(row) != 2 or min(row) <= 0 or
        any(not math.isfinite(v) for v in row) or abs(sum(row) - 1) > 1e-14 for row in measure.base_probabilities):
        raise ValueError('Invalid base probabilities')
    if measure.root_A != tuple(measure.base_probabilities[3 * p][0] for p in range(2)):
        raise ValueError('Root probabilities differ from base measure')


def objective(parameters, x, teacher, branch, measure):
    if branch not in BRANCHES + DIAGNOSTICS:
        raise ValueError('Unknown loss branch')
    validate_measure(measure)
    logits = predict(parameters, x)[1]
    logq = logits.log_softmax(-1)
    p = teacher_targets(teacher)
    if branch == 'hard_teacher_mode':
        return -(logq[0, 1] + logq[2, 1] + logq[3, 0] + logq[4, 0]) / 4
    if branch in ('fixed_soft_CE_T2_scaled', 'fixed_CE_T2_unscaled'):
        target = teacher_targets(teacher, 2.)
        ce = -(target * (logits / 2).log_softmax(-1)).sum(-1)
        scale = 4 if branch == 'fixed_soft_CE_T2_scaled' else 1
        return scale * ce[[0, 1, 3, 5]].sum() / 4
    is_ce = branch in ('fixed_CE_T1', 'expected_full_CE', 'expected_stop_CE')
    d = -(p * logq).sum(-1) if is_ce else (p * (p.log() - logq)).sum(-1)
    if branch in ('fixed_forward_KL_T1', 'fixed_CE_T1'):
        return d[[0, 1, 3, 5]].sum() / 4
    if branch == 'sampled_stop_forward_KL':
        return (d * torch.tensor(measure.visits, dtype=torch.float64)).sum() / 12
    weights = (logq.exp()[[0, 3], 0] if branch in ('expected_full_forward_KL', 'expected_full_CE')
               else torch.tensor(measure.root_A, dtype=torch.float64))
    return (d[[0, 3]] + weights * d[[1, 4]] + (1 - weights) * d[[2, 5]]).sum() / 4


def gradients(parameters, x, value):
    gs = torch.autograd.grad(value, list(parameters.values()) + [x])
    named = {name: grad.detach().reshape(-1).tolist() for name, grad in zip(parameters, gs[:-1])}
    return named, gs[-1].detach().tolist()


def evaluate_grad(parameters, x, teacher, branch, measure):
    value = objective(parameters, x, teacher, branch, measure)
    gp, gx = gradients(parameters, x, value)
    return {'loss': value.item(), 'parameter_gradients': gp, 'input_gradients': gx}


def distribution_term_gradients(parameters, x, teacher, kind):
    if kind not in ('KL', 'teacher_entropy'):
        raise ValueError('Unknown distribution term')
    per_prompt = []
    for prompt in range(2):
        logq = predict(parameters, x)[1].log_softmax(-1)
        p = teacher_targets(teacher)
        values = ((p * (p.log() - logq)).sum(-1).detach() if kind == 'KL'
                  else -(p * p.log()).sum(-1))
        base = 3 * prompt
        coefficient = (values[base + 1] - values[base + 2]).detach()
        term = coefficient * logq.exp()[base, 0] / 4
        gp, gx = gradients(parameters, x, term)
        per_prompt.append({'prompt': prompt, 'coefficient_before_dividing_by_4': coefficient.item(),
                           'parameter_gradients': gp, 'input_gradients': gx})
    return per_prompt


def measure_record(measure):
    return asdict(measure)
