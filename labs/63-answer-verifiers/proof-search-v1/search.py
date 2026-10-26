"""Four deterministic teaching proposers. They never read oracle labels."""
from copy import deepcopy
import heapq
from itertools import count
from budget import Exhausted, Ledger
from contracts import (ATOMS, canonical_bytes, check_cache, empty_cache, evidence,
                       proof_dependencies, replan, sha, validate_task, verify)

STRATEGIES = ('forward', 'best_first', 'repair', 'lemmas')

def starting_refs(task, lemmas):
    refs = {a: {'source': 'fact', 'atom': a} for a in task['world']['facts']}
    for name, atom in lemmas.items():
        refs.setdefault(atom, {'source': 'lemma', 'id': name})
    return refs

def advance(task, refs, steps, ledger):
    ledger.consume('expand_forward_state', node_expansions=1)
    for rule in task['world']['rules']:
        ledger.consume('inspect_rule', rule_checks=1)
        if rule['then'] in refs or not all(a in refs for a in rule['if']):
            continue
        premises = [refs[a] for a in rule['if']]
        hits = sum(r['source'] == 'lemma' for r in premises)
        if hits:
            ledger.consume('use_proved_lemma', cache_hits=hits)
        steps.append({'rule': rule['id'], 'premises': deepcopy(premises), 'conclusion': rule['then']})
        refs[rule['then']] = {'source': 'step', 'index': len(steps) - 1}
        return True
    return False

def derive(task, target, ledger, lemmas):
    refs, steps = starting_refs(task, lemmas), []
    while target not in refs:
        if not advance(task, refs, steps, ledger):
            return None, refs
    return {'steps': steps, 'result': refs[target]}, refs

def counter_payload(refs):
    return {'assignment': [a in refs for a in ATOMS]}

def run_search(task, strategy, limits=None):
    validate_task(task)
    if strategy not in STRATEGIES:
        raise ValueError('unknown strategy')
    ledger = Ledger(limits)
    attempts = []
    cache = plan = final = None
    status, reason = 'unknown', 'search_exhausted'

    def submit(candidate, root_task=None, candidate_cache=None, candidate_plan=None):
        # This is a deterministic proposal submission, not an LLM request.
        submitted = {'evidence': candidate, 'cache': candidate_cache, 'plan': candidate_plan}
        ledger.consume('submit_candidate', proposal_calls=1, candidates=1,
                       toy_char_tokens=len(canonical_bytes(submitted).decode('utf-8')))
        ledger.consume('verify_candidate', verifier_calls=1)
        verdict = verify(task if root_task is None else root_task, candidate, candidate_cache, candidate_plan)
        attempts.append({'candidate_sha256': sha(submitted), 'task_sha256': candidate['task_sha256'],
                         'phase': ledger.phase, 'verdict': verdict})
        return verdict

    try:
        if strategy == 'forward':
            proof, refs = derive(task, task['target'], ledger, {})
            final = evidence(task, 'proof', proof) if proof else evidence(task, 'countermodel', counter_payload(refs))
            verdict = submit(final)
            status, reason = verdict['status'], verdict['code']
        elif strategy == 'repair':
            refs, steps = starting_refs(task, {}), []
            while True:
                payload = {'steps': deepcopy(steps), 'result': refs.get(task['target'], {'source': 'fact', 'atom': task['target']})}
                candidate = evidence(task, 'proof', payload)
                verdict = submit(candidate)
                if verdict['accepted']:
                    final, status, reason = candidate, verdict['status'], verdict['code']
                    break
                if verdict['code'] != 'missing_fact':
                    reason = 'unexpected_invalid_candidate'
                    break
                # Use the missing-target feedback, then add one legal forward step.
                ledger.consume('repair_after_missing_target', repair_calls=1)
                if not advance(task, refs, steps, ledger):
                    candidate = evidence(task, 'countermodel', counter_payload(refs))
                    verdict = submit(candidate)
                    final, status, reason = candidate, verdict['status'], verdict['code']
                    break
        elif strategy == 'best_first':
            ledger.consume('build_backward_relevance', planner_calls=1)
            relevant = {task['target']}
            while True:
                new = relevant | {a for r in task['world']['rules'] if r['then'] in relevant for a in r['if']}
                if new == relevant:
                    break
                relevant = new
            refs = starting_refs(task, {})
            serial = count()
            queue = [(-len(set(refs) & relevant), 0, next(serial), refs, [])]
            seen, union = {frozenset(refs)}, set(refs)
            while queue:
                _, _, _, refs, steps = heapq.heappop(queue)
                ledger.consume('expand_queued_state', node_expansions=1)
                if task['target'] in refs:
                    final = evidence(task, 'proof', {'steps': steps, 'result': refs[task['target']]})
                    verdict = submit(final)
                    status, reason = verdict['status'], verdict['code']
                    break
                for rule in task['world']['rules']:
                    ledger.consume('inspect_rule', rule_checks=1)
                    if rule['then'] in refs or not all(a in refs for a in rule['if']):
                        continue
                    new_refs, new_steps = deepcopy(refs), deepcopy(steps)
                    new_steps.append({'rule': rule['id'], 'premises': [refs[a] for a in rule['if']], 'conclusion': rule['then']})
                    new_refs[rule['then']] = {'source': 'step', 'index': len(new_steps) - 1}
                    key = frozenset(new_refs)
                    if key in seen:
                        continue
                    seen.add(key)
                    union.update(key)
                    heapq.heappush(queue, (-len(key & relevant), len(new_steps), next(serial), new_refs, new_steps))
            else:
                final = evidence(task, 'countermodel', counter_payload(union))
                verdict = submit(final)
                status, reason = verdict['status'], verdict['code']
        else:
            ledger.consume('initial_plan', planner_calls=1)
            matching = [r for r in task['world']['rules'] if r['then'] == task['target']]
            goals = [a for a in matching[0]['if'] if a not in task['world']['facts']] if matching else []
            plan = {'version': 'plan-1', 'goals': goals}
            cache = empty_cache(task, plan)
            for i, goal in enumerate(goals):
                ledger.set_phase('lemma-' + str(i))
                lemmas = check_cache(task, cache, plan)
                proof, refs = derive(task, goal, ledger, lemmas)
                if proof is None:
                    # Keep the proved prefix, abandon the unproved suffix.
                    ledger.consume('replan_after_exhausted_subgoal', planner_calls=1)
                    new_plan = {'version': 'plan-2', 'goals': plan['goals'][:len(cache['entries'])]}
                    cache = replan(task, cache, plan, new_plan)
                    plan = new_plan
                    break
                entry = {'id': 'L' + str(i), 'target': goal, 'depends': proof_dependencies(proof), 'proof': proof}
                proposal = deepcopy(cache)
                proposal['entries'].append(entry)
                # Replay every cached entry against its declared subgoal,
                # bound to the original root task, before allowing later use.
                ledger.consume('submit_lemma', proposal_calls=1, candidates=1,
                               toy_char_tokens=len(canonical_bytes({'cache': proposal, 'plan': plan}).decode('utf-8')))
                ledger.consume('verify_lemma_cache', verifier_calls=1)
                check_cache(task, proposal, plan)
                attempts.append({'candidate_sha256': sha({'cache': proposal, 'plan': plan}),
                                 'task_sha256': sha(task), 'phase': ledger.phase,
                                 'verdict': {'status': 'subgoal_proved', 'accepted': True, 'code': 'cache_replay_passed'}})
                cache = proposal
            ledger.set_phase('final-root')
            lemmas = check_cache(task, cache, plan)
            proof, refs = derive(task, task['target'], ledger, lemmas)
            final = evidence(task, 'proof', proof) if proof else evidence(task, 'countermodel', counter_payload(refs))
            verdict = submit(final, candidate_cache=cache, candidate_plan=plan)
            status, reason = verdict['status'], verdict['code']
    except Exhausted:
        status, reason, final = 'unknown', 'budget_exhausted', None
    if status not in ('proof', 'countermodel'):
        final = None
    return {'task_id': task['id'], 'task_sha256': sha(task), 'strategy': strategy,
            'status': status, 'reason': reason, 'evidence': final, 'cache': cache, 'plan': plan,
            'attempts': attempts, 'ledger': ledger.export()}
