"""One root ledger. Phase changes never reset spent counters."""
from contracts import integer, keys, require

DEFAULT_LIMITS = {'proposal_calls': 64, 'candidates': 64, 'toy_char_tokens': 4096,
                  'verifier_calls': 64, 'rule_checks': 1024, 'node_expansions': 256,
                  'planner_calls': 8, 'repair_calls': 64, 'cache_hits': 64}

class Exhausted(Exception):
    pass

class Ledger:
    def __init__(self, limits=None):
        self.limits = dict(DEFAULT_LIMITS if limits is None else limits)
        keys(self.limits, DEFAULT_LIMITS)
        require(all(integer(v, 0, 1000000) for v in self.limits.values()), 'budget_limit')
        self.spent = dict.fromkeys(self.limits, 0)
        self.events = []
        self.phase = 'root'

    def set_phase(self, name):
        self.phase = name

    def consume(self, action, **cost):
        require(type(action) is str and bool(action), 'budget_action')
        require(set(cost) <= set(self.limits), 'budget_counter')
        require(all(integer(v, 0, 1000000) for v in cost.values()), 'budget_charge')
        failed = [k for k, v in cost.items() if self.spent[k] + v > self.limits[k]]
        if failed:
            self.events.append({'seq': len(self.events), 'phase': self.phase, 'action': action,
                                'accepted': False, 'delta': cost, 'exhausted': sorted(failed), 'operations': 1})
            raise Exhausted(','.join(failed))
        for k, v in cost.items():
            self.spent[k] += v
        if self.events and self.events[-1]['accepted'] and self.events[-1]['phase'] == self.phase and self.events[-1]['action'] == action:
            event = self.events[-1]
            for k, v in cost.items():
                event['delta'][k] = event['delta'].get(k, 0) + v
            event['operations'] += 1
        else:
            self.events.append({'seq': len(self.events), 'phase': self.phase, 'action': action,
                                'accepted': True, 'delta': dict(cost), 'operations': 1})

    def export(self):
        return {'limits': self.limits, 'spent': self.spent, 'events': self.events}

def check_ledger(ledger):
    keys(ledger, ['limits', 'spent', 'events'])
    checker = Ledger(ledger['limits'])
    keys(ledger['spent'], DEFAULT_LIMITS)
    require(all(integer(v, 0, 1000000) for v in ledger['spent'].values()), 'spent_type')
    require(type(ledger['events']) is list, 'events')
    for i, event in enumerate(ledger['events']):
        require(type(event) is dict, 'event_schema')
        expected = ['seq', 'phase', 'action', 'accepted', 'delta', 'operations']
        if event.get('accepted') is False:
            expected.append('exhausted')
        keys(event, expected)
        require(type(event['seq']) is int and event['seq'] == i, 'event_sequence')
        require(type(event['phase']) is str and type(event['action']) is str, 'event_identity')
        require(type(event['accepted']) is bool and integer(event['operations'], 1, 1000000), 'event_type')
        cost = event['delta']
        require(type(cost) is dict and set(cost) <= set(DEFAULT_LIMITS), 'event_cost')
        require(all(integer(v, 0, 1000000) for v in cost.values()), 'event_cost')
        failed = sorted(k for k, v in cost.items() if checker.spent[k] + v > checker.limits[k])
        if event['accepted']:
            require(not failed, 'ledger_overspend')
            for k, v in cost.items():
                checker.spent[k] += v
        else:
            require(bool(failed) and failed == event['exhausted'] and event['operations'] == 1, 'false_budget_failure')
    require(checker.spent == ledger['spent'], 'ledger_sum')
    return True
