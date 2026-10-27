"""Shared serialization and identity only; no generator or answer algorithm."""
from pathlib import Path
import hashlib
import json
import math

ROOT = Path(__file__).resolve().parent
SOURCE_FILES = ['common.py', 'corpus.py', 'oracle.py', 'rules.py', 'mechanisms.py',
                'run.py', 'verify_saved.py', 'test_contracts.py', 'config.json',
                'expected.json', 'README.md', 'DESIGN.md', 'SOURCES.md', 'LICENSE.md']
OUTPUT_FILES = ['problems.jsonl', 'answers.jsonl', 'worlds.jsonl', 'predictions.jsonl',
                'scores.json', 'mechanisms.json', 'generation.json']
BASELINES = ['full', 'window8', 'window16', 'window32']

def require(ok, message):
    if not ok:
        raise ValueError(message)

def identity(path):
    data = Path(path).read_bytes()
    return {'bytes': len(data), 'sha256': hashlib.sha256(data).hexdigest()}

def canonical(obj):
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(',', ':'), allow_nan=False)

def digest(obj):
    return hashlib.sha256(canonical(obj).encode('utf8')).hexdigest()

def _pairs(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, 'duplicate JSON key: '+key)
        result[key] = value
    return result

def _bad_constant(value):
    raise ValueError('non-finite JSON constant: '+value)

def _finite_tree(value):
    if isinstance(value, float):
        require(math.isfinite(value), 'non-finite JSON number')
    elif isinstance(value, dict):
        for x in value.values(): _finite_tree(x)
    elif isinstance(value, list):
        for x in value: _finite_tree(x)

def loads(text):
    result = json.loads(text, object_pairs_hook=_pairs, parse_constant=_bad_constant)
    _finite_tree(result)
    return result

def read(path):
    return loads(Path(path).read_text('utf8'))

def rows(path):
    lines = Path(path).read_text('utf8').splitlines()
    require(bool(lines) and all(x.strip() for x in lines), 'empty JSONL row/file')
    return [loads(x) for x in lines]

def save(path, value):
    with Path(path).open('x', encoding='utf8', newline='\n') as f:
        f.write(canonical(value)+'\n')

def save_rows(path, values):
    with Path(path).open('x', encoding='utf8', newline='\n') as f:
        for row in values: f.write(canonical(row)+'\n')

def exact_keys(obj, names, label):
    require(type(obj) is dict and set(obj) == set(names), label+' keys')

def integer(value, low, high, label):
    require(type(value) is int and low <= value <= high, label+' integer/range')

def same(actual, expected, label):
    # bool is not 0/1; avoid Python's permissive numeric equality.
    require(canonical(actual) == canonical(expected), label+' mismatch')
