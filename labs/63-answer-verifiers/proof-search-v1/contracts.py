"""Strict, bounded Horn-rule evidence checking. No theorem prover or model."""
import hashlib
import json
import re

ATOMS = tuple('ABCDEFGH')
SYSTEM = 'horn8-v1'

class ContractError(ValueError):
    def __init__(self, code, detail=''):
        super().__init__(code + (': ' + detail if detail else ''))
        self.code = code

def require(condition, code, detail=''):
    if not condition:
        raise ContractError(code, detail)

def keys(obj, expected, code='schema'):
    require(type(obj) is dict and set(obj) == set(expected), code)

def integer(value, low, high):
    return type(value) is int and low <= value <= high

def canonical_bytes(obj):
    return (json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(',', ':'),
                       allow_nan=False) + '\n').encode('utf-8')

def sha(obj):
    return hashlib.sha256(canonical_bytes(obj)).hexdigest()

def strict_json(raw):
    def pairs(items):
        obj = {}
        for k, v in items:
            require(k not in obj, 'duplicate_key', k)
            obj[k] = v
        return obj
    def constant(value):
        raise ContractError('nonfinite_number', value)
    return json.loads(raw, object_pairs_hook=pairs, parse_constant=constant)

def validate_world(world):
    keys(world, ['system', 'facts', 'rules'])
    require(world['system'] == SYSTEM, 'system_version')
    facts, rules = world['facts'], world['rules']
    require(type(facts) is list and 1 <= len(facts) <= 8, 'facts')
    require(all(type(a) is str and a in ATOMS for a in facts), 'atom')
    require(facts == sorted(set(facts)), 'fact_order_or_duplicate')
    require(type(rules) is list and len(rules) <= 16, 'rule_bound')
    ids, semantics = set(), set()
    for rule in rules:
        keys(rule, ['id', 'if', 'then'])
        name, premises, head = rule['id'], rule['if'], rule['then']
        require(type(name) is str and re.fullmatch(r'r[0-9]{1,2}', name), 'rule_id')
        require(name not in ids, 'duplicate_rule_id')
        require(type(premises) is list and 1 <= len(premises) <= 2, 'rule_arity')
        require(all(type(a) is str and a in ATOMS for a in premises), 'atom')
        require(premises == sorted(set(premises)), 'premise_order_or_duplicate')
        require(type(head) is str and head in ATOMS and head not in premises, 'rule_head')
        semantic = (tuple(premises), head)
        require(semantic not in semantics, 'duplicate_rule_semantics')
        ids.add(name)
        semantics.add(semantic)
    return world

def validate_task(task):
    keys(task, ['id', 'world_id', 'split', 'world', 'target'])
    validate_world(task['world'])
    require(type(task['target']) is str and task['target'] in ATOMS, 'target')
    require(type(task['world_id']) is str and re.fullmatch('[0-9a-f]{64}', task['world_id']), 'world_id')
    require(task['id'] == task['world_id'] + ':' + task['target'], 'task_id')
    require(task['split'] in ('train', 'validation', 'test'), 'split')
    return task

def validate_plan(plan):
    keys(plan, ['version', 'goals'])
    require(type(plan['version']) is str and re.fullmatch(r'plan-[0-9]{1,4}', plan['version']), 'plan_version')
    goals = plan['goals']
    require(type(goals) is list and len(goals) <= 8, 'plan_bound')
    require(all(type(a) is str and a in ATOMS for a in goals), 'plan_atom')
    require(len(goals) == len(set(goals)), 'duplicate_goal')

def reference_atom(ref, facts, steps, lemmas):
    require(type(ref) is dict and type(ref.get('source')) is str, 'reference_schema')
    if ref['source'] == 'fact':
        keys(ref, ['source', 'atom'])
        require(type(ref['atom']) is str and ref['atom'] in facts, 'missing_fact')
        return ref['atom']
    if ref['source'] == 'step':
        keys(ref, ['source', 'index'])
        require(integer(ref['index'], 0, len(steps) - 1), 'forward_or_invalid_step')
        return steps[ref['index']]
    if ref['source'] == 'lemma':
        keys(ref, ['source', 'id'])
        require(type(ref['id']) is str and ref['id'] in lemmas, 'unproved_or_cyclic_lemma')
        return lemmas[ref['id']]
    raise ContractError('reference_source')

def proof_dependencies(proof):
    refs = [proof['result']] + [r for step in proof['steps'] for r in step['premises']]
    return sorted({ref['id'] for ref in refs if ref['source'] == 'lemma'})

def check_proof(world, target, proof, lemmas):
    keys(proof, ['steps', 'result'])
    require(type(proof['steps']) is list and len(proof['steps']) <= 16, 'proof_bound')
    rules = {r['id']: r for r in world['rules']}
    derived = []
    for step in proof['steps']:
        keys(step, ['rule', 'premises', 'conclusion'])
        require(type(step['rule']) is str and step['rule'] in rules, 'unknown_rule')
        rule = rules[step['rule']]
        require(type(step['premises']) is list and len(step['premises']) == len(rule['if']), 'premise_count')
        actual = [reference_atom(ref, world['facts'], derived, lemmas) for ref in step['premises']]
        require(actual == rule['if'], 'wrong_premise')
        require(step['conclusion'] == rule['then'], 'wrong_conclusion')
        derived.append(rule['then'])
    final = reference_atom(proof['result'], world['facts'], derived, lemmas)
    require(final == target, 'wrong_target')
    return target

def empty_cache(task, plan):
    validate_plan(plan)
    return {'schema': 'horn-cache-v1', 'task_sha256': sha(task), 'context_sha256': sha(task['world']),
            'plan_sha256': sha(plan), 'entries': []}

def check_cache(task, cache, plan):
    validate_plan(plan)
    keys(cache, ['schema', 'task_sha256', 'context_sha256', 'plan_sha256', 'entries'])
    require(cache['schema'] == 'horn-cache-v1', 'cache_schema')
    require(cache['task_sha256'] == sha(task) and cache['context_sha256'] == sha(task['world']), 'cache_identity')
    require(cache['plan_sha256'] == sha(plan), 'cache_plan_identity')
    require(type(cache['entries']) is list and len(cache['entries']) <= len(plan['goals']), 'cache_prefix_bound')
    proved = {}
    for i, entry in enumerate(cache['entries']):
        keys(entry, ['id', 'target', 'depends', 'proof'])
        require(entry['id'] == 'L' + str(i) and entry['target'] == plan['goals'][i], 'cache_prefix')
        check_proof(task['world'], entry['target'], entry['proof'], proved)
        require(type(entry['depends']) is list and entry['depends'] == proof_dependencies(entry['proof']), 'cache_dependencies')
        proved[entry['id']] = entry['target']
    return proved

def replan(task, cache, old_plan, new_plan):
    check_cache(task, cache, old_plan)
    validate_plan(new_plan)
    count = len(cache['entries'])
    require(old_plan['goals'][:count] == new_plan['goals'][:count], 'changed_proven_prefix')
    new = dict(cache, plan_sha256=sha(new_plan))
    check_cache(task, new, new_plan)
    return new

def evidence(task, kind, payload):
    return {'schema': 'horn-evidence-v1', 'task_sha256': sha(task), 'kind': kind, 'payload': payload}

def verify(task, candidate, cache=None, plan=None):
    """Reject invalid evidence, not the truth of its target. Task is caller-owned."""
    validate_task(task)
    try:
        keys(candidate, ['schema', 'task_sha256', 'kind', 'payload'])
        require(candidate['schema'] == 'horn-evidence-v1', 'evidence_schema')
        require(candidate['task_sha256'] == sha(task), 'task_identity')
        require(type(candidate['kind']) is str, 'evidence_kind')
        lemmas = {}
        if cache is not None:
            require(plan is not None, 'missing_expected_plan')
            lemmas = check_cache(task, cache, plan)
        else:
            require(plan is None, 'plan_without_cache')
        kind, payload = candidate['kind'], candidate['payload']
        if kind == 'proof':
            check_proof(task['world'], task['target'], payload, lemmas)
            return {'status': 'proof', 'accepted': True, 'code': 'full_replay_passed'}
        if kind == 'countermodel':
            keys(payload, ['assignment'])
            values = payload['assignment']
            require(type(values) is list and len(values) == 8 and all(type(v) is bool for v in values), 'assignment')
            env = dict(zip(ATOMS, values))
            require(all(env[a] for a in task['world']['facts']), 'countermodel_missing_fact')
            for rule in task['world']['rules']:
                require(not all(env[a] for a in rule['if']) or env[rule['then']], 'countermodel_breaks_rule')
            require(not env[task['target']], 'countermodel_target_true')
            return {'status': 'countermodel', 'accepted': True, 'code': 'countermodel_checked'}
        if kind == 'unknown':
            keys(payload, ['reason'])
            require(payload['reason'] in ('budget_exhausted', 'search_exhausted'), 'unknown_reason')
            return {'status': 'unknown', 'accepted': False, 'code': payload['reason']}
        raise ContractError('evidence_kind')
    except ContractError as exc:
        return {'status': 'invalid', 'accepted': False, 'code': exc.code}
