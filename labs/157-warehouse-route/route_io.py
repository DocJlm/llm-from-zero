"""Strict public task/response protocol; no transition, truth or training imports."""
import hashlib
import json
from pathlib import Path

VERSION = 'warehouse-route-v1'
SYMBOLS = tuple('ABCDEFGHIJ')


def canonical_json(obj):
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(',', ':'), allow_nan=False)


def digest(obj):
    return hashlib.sha256(canonical_json(obj).encode('utf8')).hexdigest()


def validate_task(task):
    if not isinstance(task, dict) or set(task) != {'id', 'version', 'nodes', 'edges', 'start', 'goal', 'waypoints', 'max_actions'}:
        raise ValueError('task keys')
    if task['version'] != VERSION or not isinstance(task['id'], str) or not task['id']:
        raise ValueError('task identity/version')
    nodes = task['nodes']
    if not isinstance(nodes, list) or not 6 <= len(nodes) <= 10 or any(not isinstance(x, str) or x not in SYMBOLS for x in nodes) or len(set(nodes)) != len(nodes):
        raise ValueError('nodes')
    waypoints = task['waypoints']
    if not isinstance(waypoints, list) or len(waypoints) != 2:
        raise ValueError('waypoints')
    roles = [task['start'], task['goal']] + waypoints
    if any(not isinstance(x, str) or x not in nodes for x in roles) or len(set(roles)) != 4:
        raise ValueError('roles must be distinct members')
    if type(task['max_actions']) is not int or not 1 <= task['max_actions'] <= 64:
        raise ValueError('max_actions')
    edges = task['edges']
    if not isinstance(edges, list):
        raise ValueError('edges')
    for e in edges:
        if not isinstance(e, list) or len(e) != 2 or any(not isinstance(x, str) or x not in nodes for x in e) or e[0] == e[1]:
            raise ValueError('edge')
    if len({tuple(e) for e in edges}) != len(edges):
        raise ValueError('duplicate edge')
    return task


def content_hash(task):
    validate_task(task)
    return digest({k: v for k, v in task.items() if k != 'id'})


def read_jsonl(path):
    def unique_pairs(pairs):
        d = {}
        for k, v in pairs:
            if k in d:
                raise ValueError('duplicate JSON key')
            d[k] = v
        return d
    rows = []
    for i, line in enumerate(Path(path).read_text(encoding='utf8').splitlines(), 1):
        if not line.strip():
            raise ValueError(f'blank row {i}')
        rows.append(json.loads(line, object_pairs_hook=unique_pairs,
                               parse_constant=lambda x: (_ for _ in ()).throw(ValueError(x))))
    return rows


def write_jsonl(path, rows):
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open('x', encoding='utf8', newline='\n') as f:
        for row in rows:
            f.write(canonical_json(row) + '\n')


def write_json(path, obj):
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open('x', encoding='utf8', newline='\n') as f:
        f.write(json.dumps(obj, ensure_ascii=False, indent=2, allow_nan=False) + '\n')


def unique_tasks(rows):
    out = {}
    for row in rows:
        validate_task(row)
        if row['id'] in out:
            raise ValueError('duplicate input identity')
        out[row['id']] = row
    if not out:
        raise ValueError('empty evaluation denominator')
    return out
