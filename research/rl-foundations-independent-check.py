"""Bounded read-only audit of Lab58; no optimizer updates or new recipe search."""
import argparse
from copy import deepcopy
from fractions import Fraction
from hashlib import sha256
import importlib
from itertools import product
import json
import math
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT / 'labs/58-policy-gradient-tree'
FREEZE = ROOT / 'research/reading/rl-foundations-course-freeze.json'
# Explicit expected value from the handoff, not a live recomputed expectation.
EXPECTED_FREEZE = '1399eadde2781d8ac81ca53e90556dc4c2da7b24e9c730f7b78f7d61a64f93ce'


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def load(path):
    return json.loads(path.read_text(encoding='utf-8'))


def sigmoid(z):
    return 1 / (1 + math.exp(-z))


def explicit_path_values(logits, fixture):
    probs = [sigmoid(v) for v in logits]
    rows = []
    for first, second in product((0, 1), repeat=2):
        path = ('A' if first else 'B') + ('A' if second else 'B')
        states = [0, 1 if first else 2]
        actions = [first, second]
        probability = math.prod(probs[s] if a else 1 - probs[s] for s, a in zip(states, actions))
        reward = [fixture['first_reward'][path[0]], fixture['last_reward'][path]]
        score = [[0.0] * 3 for _ in range(2)]
        for t, (s, a) in enumerate(zip(states, actions)):
            score[t][s] = a - probs[s]
        rows.append((probability, reward, score))
    return rows


def expected_reward(logits, fixture):
    return math.fsum(p * sum(r) for p, r, _ in explicit_path_values(logits, fixture))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError(args.output)
    assert digest(FREEZE) == EXPECTED_FREEZE
    frozen = load(FREEZE)
    entries = frozen['products'] + frozen['dependencies']
    for entry in entries:
        p = ROOT / entry['path']
        assert digest(p) == entry['sha256'] and p.stat().st_size == entry['bytes'], entry['path']
    before = {entry['path']: digest(ROOT / entry['path']) for entry in entries}
    sys.path.insert(0, str(LAB))
    import torch
    policy = importlib.import_module('policy')
    runner = importlib.import_module('run_lab')
    torch.set_num_threads(1)
    original = load(LAB / 'fixture.json')
    checks = []

    def check(name, condition, detail=None):
        assert condition, (name, detail)
        checks.append({'name': name, 'passed': True, 'detail': detail})

    # Different logits and past rewards; explicit path enumeration is independent
    # of the author's simplified polynomial. Do not invoke any optimizer.
    fixture = deepcopy(original)
    fixture['first_reward'] = {'A': 5, 'B': -2}
    fixture['uniform_denominator'] = 10
    fixture['uniform_numerators'] = [[[1, 8], [4, 2], [8, 6]]]
    logits = [math.log(p / (1-p)) for p in (.23, .61, .37)]
    rows = explicit_path_values(logits, fixture)
    full = [math.fsum(p * sum(r) * (s[0][j] + s[1][j]) for p, r, s in rows) for j in range(3)]
    rtg = [math.fsum(p * (sum(r)*s[0][j] + r[1]*s[1][j]) for p, r, s in rows) for j in range(3)]
    past = [math.fsum(p * r[0] * s[1][j] for p, r, s in rows) for j in range(3)]
    check('past_reward_second_action_score_cancels_under_true_path_probability',
          max(abs(v) for v in past) < 1e-15, past)
    check('full_and_reward_to_go_expectations_agree_at_new_point_and_rewards',
          max(abs(a-b) for a,b in zip(full,rtg)) < 1e-15, {'full':full, 'rtg':rtg})
    z = policy.parameter(logits)
    objective = policy.exact_return(z, fixture)
    objective.backward()
    check('torch_full_enumeration_matches_new_explicit_score_sum',
          abs(float(objective.detach()) - expected_reward(logits,fixture)) < 1e-14
          and max(abs(a-b) for a,b in zip(z.grad.tolist(),full)) < 1e-14,
          {'J':float(objective.detach()), 'gradient':z.grad.tolist()})
    direction = [.3, -.7, .2]
    h = 2e-6
    perturbed = lambda sign:[a + sign*h*d for a,d in zip(logits,direction)]
    exact_fd = (expected_reward(perturbed(1),fixture)-expected_reward(perturbed(-1),fixture))/(2*h)
    check('new_directional_exact_derivative', abs(exact_fd-sum(a*d for a,d in zip(full,direction))) < 2e-9,
          {'central_difference':exact_fd, 'dot_gradient':sum(a*d for a,d in zip(full,direction))})
    for variant in ('fixed_tape_full_return','fixed_tape_reward_to_go'):
        z = policy.parameter(logits)
        loss,traces = policy.loss_and_traces(z,fixture,variant,0)
        loss.backward()
        def frozen_loss(zs):
            probs = [sigmoid(v) for v in zs]
            total = 0.0
            for trace in traces:
                weights = [sum(trace['rewards'])]*2 if variant.endswith('full_return') else [sum(trace['rewards']),trace['rewards'][1]]
                total += sum(w*math.log(probs[s] if a else 1-probs[s])
                             for s,a,w in zip(trace['states'],trace['actions'],weights))
            return -total/len(traces)
        fd = (frozen_loss(perturbed(1))-frozen_loss(perturbed(-1)))/(2*h)
        dot = sum(a*d for a,d in zip(z.grad.tolist(),direction))
        check(variant+'_new_three_episode_directional_fixed_sample',
              abs(fd-dot)<2e-9 and abs(float(loss.detach())-frozen_loss(logits))<1e-14,
              {'loss':float(loss.detach()),'directional_difference':fd,'dot_gradient':dot,
               'paths':[t['actions'] for t in traces]})
    low = logits.copy();high=logits.copy()
    low[0] = math.log(.3/.7);high[0] = 0.
    low_paths = policy.loss_and_traces(policy.parameter(low),fixture,'fixed_tape_full_return',0)[1]
    high_paths = policy.loss_and_traces(policy.parameter(high),fixture,'fixed_tape_full_return',0)[1]
    check('same_input_table_is_not_a_frozen_action_table',
          low_paths[1]['actions'][0]==0 and high_paths[1]['actions'][0]==1,
          {'u':.4,'low_action':low_paths[1]['actions'],'high_action':high_paths[1]['actions']})
    # A length-one/length-three counterexample to an overly broad prose claim.
    contributions = [[Fraction(2)],[Fraction(1),Fraction(3),Fraction(5)]]
    episode_sum_mean = sum(map(sum,contributions))/2
    global_token_mean = sum(map(sum,contributions))/4
    mean_of_episode_means = sum(sum(row)/len(row) for row in contributions)/2
    check('variable_length_global_token_mean_only_changes_batch_scalar',
          global_token_mean==episode_sum_mean/2 and mean_of_episode_means!=global_token_mean,
          {'lengths':[1,3],'episode_sum_mean':str(episode_sum_mean),
           'global_token_mean':str(global_token_mean), 'mean_of_episode_means':str(mean_of_episode_means),
           'episode_relative_coefficients_for_global_vs_episode_sum':'both 1:1; only per-episode token means give 1:1/3'})

    # Four bounded saved-artifact counterexamples; verify_saved performs no SGD.
    source = LAB / 'outputs/cpu-formal-v1'
    variant = 'fixed_tape_full_return'
    cases = [
        ('step1_logits_changed', f'{variant}-step1.json', ['logits',0], .123),
        ('step1_recipe_changed', f'{variant}-step1.json', ['variant'], 'fixed_tape_reward_to_go'),
        ('resumed_recipe_changed', f'{variant}-resumed.json', ['variant'], 'fixed_tape_reward_to_go'),
        ('resumed_software_changed', f'{variant}-resumed.json', ['software','torch'], '0.0.invalid'),
    ]
    workspace = ROOT / 'research/rl-foundations-independent-tmp'
    workspace.mkdir(exist_ok=True)
    temp = Path(tempfile.mkdtemp(prefix='saved-',dir=workspace)).resolve()
    counterexamples=[]
    try:
        for name,filename,keys,value in cases:
            dest=temp/name;dest.mkdir()
            for source_path in source.glob('*.json'):
                shutil.copy2(source_path,dest/source_path.name)
            altered=load(dest/filename);cursor=altered
            for key in keys[:-1]:cursor=cursor[key]
            old=cursor[keys[-1]];cursor[keys[-1]]=value
            (dest/filename).write_text(json.dumps(altered,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
            command=[sys.executable,'-B','-X','utf8',str(LAB/'verify_saved.py'),str(dest)]
            result=subprocess.run(command,cwd=ROOT.parent,capture_output=True,text=True,encoding='utf-8',check=False)
            evidence={'case':name,'file':filename,'field_path':keys,'before':old,'after':value,
                      'command':command,'returncode':result.returncode,'stdout':result.stdout,'stderr':result.stderr,
                      'accepted_by_saved_verifier':result.returncode==0}
            if filename.endswith('step1.json'):
                ck, restored=runner.restore(dest/filename,original)
                evidence['accepted_by_restore_without_step']=True
                evidence['restored_variant']=ck['variant']
                evidence['restored_logits']=restored.detach().tolist()
                evidence['continuous_step1_logits']=load(source/filename)['logits']
            assert evidence['accepted_by_saved_verifier'], evidence
            counterexamples.append(evidence)
    finally:
        assert temp.is_relative_to(workspace.resolve()) and temp.parent==workspace.resolve()
        shutil.rmtree(temp)
    after={path:digest(ROOT/path) for path in before}
    assert before==after
    payload={'status':'completed_with_saved_identity_gaps_and_reduction_wording_issue',
             'author_freeze_sha256':digest(FREEZE),'frozen_products_verified':len(frozen['products']),
             'frozen_dependencies_verified':len(frozen['dependencies']),
             'independent_checks':checks,'independent_check_count':len(checks),
             'counterexamples':counterexamples,'all_author_identities_unchanged':True,
             'author_identity_snapshot':before,'script_sha256':digest(Path(__file__)),
             'scope':'No optimizer step. New-point exact/causal/directional derivative and three-episode checks; four saved-artifact copy mutations passed old verifier. restore called without take_step. Original outputs untouched.'}
    with args.output.open('x',encoding='utf-8') as f:
        json.dump(payload,f,ensure_ascii=False,indent=2);f.write('\n')
    print(json.dumps({'status':payload['status'],'checks':len(checks),'accepted_bad_copies':len(counterexamples),
                      'originals_unchanged':True}))


if __name__=='__main__':main()
