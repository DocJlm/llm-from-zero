"""Behavioral, gradient, identity, and independent scalar checks for Lab51."""
import copy
import json
import math
from pathlib import Path
import torch
from mechanisms import (Cache, tensors, run_recurrent, run_dense, run_chunked, objective)
from oracle import values_from_fixture, scalar_run, finite_differences, max_difference, paths
from state_io import make_payload, load_payload, digest

HERE = Path(__file__).resolve().parent
METHODS = (run_recurrent, run_dense, run_chunked)
LEAVES = ('X', 'a', 'B', 'C', 'initial_state', 'write_gain')


def kwargs(v, f):
    return dict(v, doc=f['doc'], valid=f['valid'], initial_doc=f['initial_doc'])


def grads(y, v, f):
    return dict(zip(LEAVES, torch.autograd.grad(objective(y, f['valid']), [v[k] for k in LEAVES])))


def check_all(f):
    torch.set_num_threads(1)
    checks, details = [], {}

    def ok(name, condition, evidence=None):
        if not bool(condition):
            raise AssertionError(name)
        checks.append({'name': name, 'passed': True, 'evidence': evidence})

    def close(name, actual, expected, tolerance=1e-10):
        if torch.is_tensor(actual):
            actual = actual.detach().tolist()
        if torch.is_tensor(expected):
            expected = expected.detach().tolist()
        err = max_difference(actual, expected)
        ok(name, err <= tolerance, {'max_abs_error': err, 'tolerance': tolerance})
        return err

    def rejects(name, action):
        try:
            action()
        except (ValueError, TypeError, RuntimeError) as e:
            ok(name, True, {'type': type(e).__name__, 'reason': str(e)})
        else:
            raise AssertionError(name + ': accepted an invalid request')

    raw = values_from_fixture(f)
    ref, ref_cache = scalar_run(raw, f['doc'], f['valid'], f['initial_doc'])
    runs, gradients = {}, {}
    for fn in METHODS:
        v = tensors(f, True)
        y, cache = fn(**kwargs(v, f), chunk_plan=[3,3,1])
        close(fn.__name__ + '_output_vs_scalar', y, ref)
        close(fn.__name__ + '_final_vs_scalar', cache.values, ref_cache['state'])
        ok(fn.__name__ + '_metadata', cache.current_doc == ref_cache['current_doc'] and
           cache.seen_docs == ref_cache['seen_docs'] and cache.counts == ref_cache['counts'] and cache.cursor == 7)
        gradients[fn.__name__] = grads(y, v, f)
        runs[fn.__name__] = {'output': y.detach().tolist(), 'final_state': cache.values.detach().tolist(),
                                'objective': float(objective(y, f['valid']).detach())}
    baseline = gradients['run_recurrent']
    for name in ('run_dense', 'run_chunked'):
        for k in LEAVES:
            close(name+'_full_gradient_'+k, gradients[name][k], baseline[k])
    differences = finite_differences(raw, f['doc'], f['valid'], f['initial_doc'], f['finite_difference_h'])
    gradient_errors = {}
    for k in LEAVES:
        gradient_errors[k] = close('scalar_finite_difference_all_'+k, baseline[k], differences[k], 2e-8)
    details['gradient_coordinates'] = {k: len(list(paths(raw[k]))) for k in LEAVES}
    details['scalar_fd_max_errors'] = gradient_errors
    details['gradients'] = {k: baseline[k].tolist() for k in LEAVES}
    details['finite_difference_gradients'] = differences

    for plan in f['chunk_plans']:
        v = tensors(f, True)
        y, cache = run_chunked(**kwargs(v, f), chunk_plan=plan)
        close('chunk_plan_'+str(plan), y, ref)
        close('chunk_final_'+str(plan), cache.values, ref_cache['state'])
        for k, g in grads(y, v, f).items():
            close('chunk_gradient_'+str(plan)+'_'+k, g, baseline[k])

    # Full graph survives an in-memory state boundary at a non-chunk-aligned cursor.
    v = tensors(f, True)
    first, cache = run_recurrent(**kwargs(v, f), end=4)
    last, cache = run_recurrent(**kwargs(v, f), cache=cache)
    y = torch.cat((first, last), dim=1)
    close('memory_resume_full_output', y, ref, 0)
    for k, g in grads(y, v, f).items():
        # Shared-parameter additions can be accumulated in a different graph order.
        close('memory_resume_gradient_'+k, g, baseline[k], 1e-12)

    # JSON numerical round-trip intentionally breaks the prefix graph.
    v = tensors(f, True)
    prefix, mid = run_recurrent(**kwargs(v, f), end=4)
    payload = make_payload(mid, f)
    decoded = json.loads(json.dumps(payload, allow_nan=False))
    restored = load_payload(decoded, f)
    ok('json_state_has_no_prefix_graph', restored.values.grad_fn is None and not restored.values.requires_grad)
    suffix, restored_end = run_recurrent(**kwargs(v, f), cache=restored)
    close('json_resume_numerical_suffix', suffix, [row[4:] for row in ref], 0)
    close('json_resume_numerical_final', restored_end.values, ref_cache['state'], 0)
    dx = torch.autograd.grad(suffix.square().sum(), v['X'])[0]
    ok('json_prefix_input_gradient_is_zero', int(torch.count_nonzero(dx[:, :4])) == 0)
    ok('json_suffix_gradient_nonzero_control', int(torch.count_nonzero(dx[:, 4:])) > 0)
    rejects('json_require_graph_rejected', lambda: load_payload(decoded, f, require_graph=True))
    parameter_changed = copy.deepcopy(f)
    parameter_changed['parameters']['write_gain'][0][0] += .25
    rejects('changed_actual_parameter_rejects_old_state', lambda: load_payload(decoded, parameter_changed))
    rejects('changed_parameter_rejects_memory_state', lambda: run_recurrent(
        **kwargs(tensors(parameter_changed), parameter_changed), cache=mid))
    rejects('cannot_relabel_old_state_with_new_parameters_at_save',lambda:make_payload(mid,parameter_changed))
    changed_data = copy.deepcopy(f)
    changed_data['X'][0][0][0][0] += .25
    rejects('changed_input_rejects_old_state', lambda: load_payload(decoded, changed_data))
    rejects('cannot_relabel_old_state_with_new_inputs_at_save',lambda:make_payload(mid,changed_data))
    rejects('changed_inputs_reject_memory_state',lambda:run_recurrent(**kwargs(tensors(changed_data),changed_data),cache=mid))
    corrupt = copy.deepcopy(decoded)
    corrupt['state'][0][0][0][0] += 1
    rejects('corrupt_state_digest_rejected', lambda: load_payload(corrupt, f))
    bad_meta = copy.deepcopy(decoded)
    bad_meta['metadata']['counts'][0] += 1
    bad_meta['payload_sha256'] = digest({k:v for k,v in bad_meta.items() if k!='payload_sha256'})
    rejects('self_consistent_digest_wrong_prefix_metadata_rejected', lambda: load_payload(bad_meta, f))
    bad_cursor = copy.deepcopy(decoded)
    bad_cursor['metadata']['cursor'] = 99
    bad_cursor['payload_sha256'] = digest({k:v for k,v in bad_cursor.items() if k!='payload_sha256'})
    rejects('cursor_outside_input_rejected', lambda: load_payload(bad_cursor, f))
    bad_source = copy.deepcopy(decoded)
    bad_source['identity']['source_sha256']['mechanisms.py'] = '0'*64
    bad_source['payload_sha256'] = digest({k:v for k,v in bad_source.items() if k!='payload_sha256'})
    rejects('changed_core_source_rejected', lambda: load_payload(bad_source, f))

    # Only one head loses its old state at a=0, but still receives the current write.
    zero = copy.deepcopy(f)
    z = f['zero_decay_case']
    zero['a'][z['batch']][z['time']][z['head']] = 0
    zr, zs = scalar_run(values_from_fixture(zero), zero['doc'], zero['valid'], zero['initial_doc'])
    for fn in METHODS:
        y, s = fn(**kwargs(tensors(zero), zero), chunk_plan=[3,3,1])
        close(fn.__name__+'_exact_zero_decay', y, zr)
        close(fn.__name__+'_exact_zero_decay_final', s.values, zs['state'])
    _, before = run_recurrent(**kwargs(tensors(zero), zero), end=5)
    t, h = z['time'], z['head']
    expected_write = torch.tensor(zero['X'][0][t][h], dtype=torch.float64)[:, None] * (
        torch.tensor(zero['B'][0][t][h], dtype=torch.float64) *
        torch.tensor(zero['parameters']['write_gain'][h], dtype=torch.float64))[None, :]
    close('zero_decay_still_writes_current_token', before.values[0,h], expected_write, 0)

    padding = copy.deepcopy(f)
    for b in range(2):
        for t in range(7):
            if not f['valid'][b][t]:
                padding['X'][b][t] = [[-99,88,-77],[66,-55,44]]
                padding['B'][b][t] = [[10,20],[30,40]]
                padding['C'][b][t] = [[-20,10],[40,-30]]
                padding['a'][b][t] = [.01,.99]
    for fn in METHODS:
        y, s = fn(**kwargs(tensors(padding), padding), chunk_plan=[3,3,1])
        close(fn.__name__+'_padding_values_irrelevant', y, ref)
        close(fn.__name__+'_padding_final_irrelevant', s.values, ref_cache['state'])
    for k in ('X','a','B','C'):
        forbidden = [baseline[k][b,t].reshape(-1) for b in range(2) for t in range(7) if not f['valid'][b][t]]
        ok('padding_gradient_zero_'+k, int(torch.count_nonzero(torch.cat(forbidden))) == 0)

    v = tensors(f, True)
    y, s = run_chunked(**kwargs(v, f), chunk_plan=[3,3,1])
    selected = torch.autograd.grad(y[0,5,0,0], [v[k] for k in LEAVES], retain_graph=True)
    forbidden_count, max_forbidden = 0, 0.0
    for k, g in zip(LEAVES, selected):
        if k in ('X','a','B','C'):
            for b in range(2):
                for t in range(7):
                    for h in range(2):
                        allowed = b==0 and h==0 and t<=5 and f['valid'][b][t] and f['doc'][b][t]==32
                        if k=='C':
                            allowed = allowed and t==5
                        if not allowed:
                            forbidden_count += g[b,t,h].numel()
                            max_forbidden = max(max_forbidden, float(g[b,t,h].abs().max()))
        elif k=='initial_state':
            forbidden_count += g.numel()
            max_forbidden = max(max_forbidden, float(g.abs().max()))
        else:
            forbidden_count += g[1].numel()
            max_forbidden = max(max_forbidden, float(g[1].abs().max()))
    ok('selected_output_future_other_head_batch_doc_paths_zero', max_forbidden==0,
       {'forbidden_coordinates': forbidden_count, 'max_abs_gradient': max_forbidden})
    ok('selected_output_allowed_path_control', float(selected[0][0,5,0,0].abs()) > 0)
    first_grad = torch.autograd.grad(y[0,1,1,0], v['initial_state'])[0]
    ok('first_document_uses_nonzero_initial_state', float(first_grad[0,1].abs().sum()) > 0)

    # T=0, all-padding, explicit empty block, nonzero initial state preservation.
    empty = tensors(f, True)
    for k in ('X','a','B','C'):
        empty[k] = empty[k][:, :0]
    ek = dict(empty, doc=[[],[]], valid=[[],[]], initial_doc=f['initial_doc'])
    for fn in METHODS:
        y, state = fn(**ek, chunk_plan=[0,0])
        ok(fn.__name__+'_empty_shape', tuple(y.shape)==(2,0,2,3))
        close(fn.__name__+'_empty_preserves_initial', state.values, empty['initial_state'], 0)
        ok(fn.__name__+'_empty_metadata', state.cursor==0 and state.counts==[0,0])
    apad = copy.deepcopy(f)
    apad['valid'] = [[False]*7 for _ in range(2)]
    apad['doc'] = [[-1]*7 for _ in range(2)]
    for fn in METHODS:
        y, state = fn(**kwargs(tensors(apad), apad), chunk_plan=[3,3,1])
        ok(fn.__name__+'_all_padding_output_zero', int(torch.count_nonzero(y))==0)
        close(fn.__name__+'_all_padding_state_preserved', state.values, apad['initial_state'], 0)
        rejects(fn.__name__+'_empty_mean_objective_rejected', lambda: objective(y, apad['valid']))
    basekw = kwargs(tensors(f), f)
    rejects('negative_chunk_rejected', lambda: run_chunked(**basekw, chunk_plan=[3,-1,5]))
    rejects('wrong_chunk_sum_rejected', lambda: run_chunked(**basekw, chunk_plan=[3,3]))
    bad = dict(basekw, X=basekw['X'].float())
    rejects('wrong_dtype_rejected', lambda: run_recurrent(**bad))
    bad = dict(basekw, a=basekw['a'].clone())
    bad['a'][0,0,0] = float('nan')
    rejects('nonfinite_input_rejected', lambda: run_dense(**bad))
    bad = dict(basekw, a=basekw['a']+1)
    rejects('invalid_discrete_decay_rejected', lambda: run_chunked(**bad))
    bdoc = copy.deepcopy(f['doc']); bdoc[0][-1] = 31
    rejects('closed_document_reappearance_rejected', lambda: run_recurrent(**dict(basekw,doc=bdoc)))
    rejects('wrong_state_shape_rejected', lambda: run_recurrent(**dict(basekw,initial_state=basekw['initial_state'][...,:1])))

    # An independent nonsquare shape, with local generator and its actual arrays retained.
    generator = torch.Generator(device='cpu').manual_seed(f['independent_seed'])
    def draw(shape):
        return torch.randn(shape,dtype=torch.float64,generator=generator).tolist()
    second = {
        'X':draw((1,5,1,2)), 'a':(.1+.8*torch.rand((1,5,1),dtype=torch.float64,generator=generator)).tolist(),
        'B':draw((1,5,1,3)), 'C':draw((1,5,1,3)), 'initial_state':draw((1,1,2,3)),
        'parameters':{'write_gain':draw((1,3))}, 'initial_doc':[51],
        'doc':[[51,51,-1,51,52]], 'valid':[[True,True,False,True,True]],
    }
    sr, ss = scalar_run(values_from_fixture(second),second['doc'],second['valid'],second['initial_doc'])
    second_grad = None
    for fn in METHODS:
        sv = tensors(second, True)
        yy, st = fn(**kwargs(sv,second),chunk_plan=[2,2,1])
        close(fn.__name__+'_independent_shape_output',yy,sr)
        close(fn.__name__+'_independent_shape_final',st.values,ss['state'])
        gg = grads(yy,sv,second)
        if second_grad is None:
            second_grad = gg
        else:
            for k in LEAVES:
                close(fn.__name__+'_independent_shape_gradient_'+k,gg[k],second_grad[k])
    details['independent_shape_fixture'] = second

    # A / B / D / F: deliberately separate scalar examples, no training.
    from fractions import Fraction as Q
    x = [Q(2),Q(-1),Q(3)]
    A, bvec, cvec = [Q(1,2),Q(1,4)], [Q(1),Q(2)], [Q(3),Q(-1)]
    def lti(h0):
        h, ys = list(h0), []
        for token in x:
            h = [A[n]*h[n]+bvec[n]*token for n in range(2)]
            ys.append(sum(cvec[n]*h[n] for n in range(2)))
        return ys
    kernel = [sum(cvec[n]*A[n]**lag*bvec[n] for n in range(2)) for lag in range(3)]
    conv = [sum(kernel[t-j]*x[j] for j in range(t+1)) for t in range(3)]
    ok('two_state_lti_convolution_exact', lti([0,0])==conv==[Q(2),Q(1),Q(13,4)])
    ok('nonzero_initial_term_exact', lti([1,-2])==[Q(4),Q(15,8),Q(117,32)])
    def selective(sequence):
        state, ys = 0.0, []
        for token in sequence:
            input_dependent_B = token
            state = .5*state + input_dependent_B*token
            ys.append(state)
        return ys
    separate = [u+v for u,v in zip(selective([1,0]),selective([1,0]))]
    combined = selective([2,0])
    ok('input_dependent_B_breaks_additivity', separate==[2,1] and combined==[4,2])
    stable, amplifying = [.5**t for t in (1,2,3)], [1.5**t for t in (1,2,3)]
    ok('decay_and_amplification', stable==[.5,.25,.125] and amplifying==[1.5,2.25,3.375])
    dt = math.log(2)
    exact = math.exp(-dt)*1 + (-math.expm1(-dt))*2
    approximate = math.exp(-dt)*1 + dt*2
    ok('exact_zoh_not_delta_B', abs(exact-1.5)<1e-15 and abs(approximate-1.8862943611198906)<1e-15)
    ok('A_zero_ZOH_limit', 2*.3==.6)
    wrong_boundary = .5*(0*17+5)
    correct_boundary = 0*5+0
    ok('old_last_reset_counterexample', wrong_boundary==2.5 and correct_boundary==0)
    a_leaf = torch.tensor(.25,dtype=torch.float64,requires_grad=True)
    loss = .5*(2*a_leaf-1)**2
    derivative = torch.autograd.grad(loss,a_leaf)[0]
    eps = 1e-6
    fd = (.5*(2*(.25+eps)-1)**2-.5*(2*(.25-eps)-1)**2)/(2*eps)
    ok('scalar_parameter_gradient', float(loss.detach())==.125 and float(derivative)==-1 and abs(fd+1)<1e-9)
    w = torch.tensor(math.log(2),dtype=torch.float64,requires_grad=True)
    decay = torch.exp(-torch.exp(w)*dt)
    gradw = torch.autograd.grad(.5*(2*decay-1)**2,w)[0]
    ok('stable_parameterization_chain_rule', abs(float(gradw)-.5*dt)<1e-15)
    details['teaching_examples'] = {'lti_output':[float(z) for z in conv], 'lti_kernel':[float(z) for z in kernel],
        'nonzero_initial_output':[float(z) for z in lti([1,-2])], 'selective_additive_sum':separate,
        'selective_combined_input':combined, 'stable_trace':stable, 'amplifying_trace':amplifying,
        'zoh_exact':exact,'delta_B_approximation':approximate,'wrong_boundary':wrong_boundary,
        'correct_boundary':correct_boundary,'scalar_loss':.125,'scalar_derivative':-1,
        'stable_parameter_w_derivative':float(gradw), 'single_layer_ssd_state_bytes':2*2*3*2*8}
    details['runs'] = runs
    details['metadata'] = {k:ref_cache[k] for k in ('current_doc','seen_docs','counts','cursor')}
    details['checkpoint_payload'] = payload
    return {'checks':checks,'check_count':len(checks),'all_passed':True,'details':details,
            'scope':'CPU float64 mechanisms and derivatives only; no training, speed, or full Mamba block.'}


if __name__ == '__main__':
    fixture = json.loads((HERE/'fixture.json').read_text(encoding='utf-8'))
    report = check_all(fixture)
    print(json.dumps({'check_count':report['check_count'],'all_passed':report['all_passed'],
                      'fd_max_errors':report['details']['scalar_fd_max_errors']},ensure_ascii=False,indent=2))
