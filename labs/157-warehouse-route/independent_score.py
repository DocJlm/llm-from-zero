"""Independent complete-output grader. Imports only the public I/O contract."""
from collections import Counter
from route_io import content_hash, unique_tasks


def grade(task, actions):
    # Validate every supplied token, including suffixes after STOP.
    def fail(reason):
        return {'success': False, 'reason': reason, 'actions': len(actions) if isinstance(actions, list) else None}
    if not isinstance(actions, list) or any(not isinstance(a, str) for a in actions):
        return fail('invalid_format')
    if not actions:
        return fail('empty_output')
    if any(a not in task['nodes'] and a != 'STOP' for a in actions):
        return fail('unknown_action')
    if actions.count('STOP') != 1 or actions[-1] != 'STOP':
        return fail('stop_contract')
    if len(actions) > task['max_actions']:
        return fail('over_budget')
    previous, picked = task['start'], 0
    for node in actions[:-1]:
        if [previous, node] not in task['edges']:
            return fail('missing_edge')
        if node == task['waypoints'][1] and picked == 0:
            return fail('order_violation')
        if picked < 2 and node == task['waypoints'][picked]:
            picked += 1
        previous = node
    if picked != 2:
        return fail('missing_pickup')
    if previous != task['goal']:
        return fail('wrong_endpoint')
    return {'success': True, 'reason': 'success', 'actions': len(actions)}


def score(inputs, responses):
    tasks = unique_tasks(inputs)
    indexed, unknown, malformed = {}, [], 0
    for row in responses:
        if not isinstance(row, dict) or not isinstance(row.get('id'), str):
            malformed += 1
            continue
        if row['id'] not in tasks:
            unknown.append(row['id'])
            continue
        indexed.setdefault(row['id'], []).append(row)
    details = []
    for ident, task in tasks.items():
        matches = indexed.get(ident, [])
        reason = None
        if not matches:
            reason = 'missing_response'
        elif len(matches) != 1:
            reason = 'duplicate_response'
        else:
            row = matches[0]
            if set(row) != {'id', 'input_hash', 'status', 'actions'} or row['input_hash'] != content_hash(task):
                reason = 'response_contract'
            elif row['status'] != 'ok':
                reason = 'execution_failure'
        result = {'success': False, 'reason': reason, 'actions': None} if reason else grade(task, matches[0]['actions'])
        details.append({'id': ident, **result})
    good = sum(x['success'] for x in details)
    valid = not unknown and not malformed and all(len(v) == 1 for v in indexed.values())
    # Per-task results remain inspectable; an invalid submission has no reportable aggregate.
    return {'denominator': len(tasks), 'successes': good, 'success_rate': good / len(tasks) if valid else None,
            'submission_valid': valid, 'unknown_ids': unknown, 'malformed_rows': malformed,
            'reasons': dict(Counter(x['reason'] for x in details)), 'details': details}
