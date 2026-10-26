"""Local output transactions; saved Python is identity evidence, never executed."""
from pathlib import Path
import hashlib
import os
import uuid
from contracts import canonical_bytes, require, strict_json

HERE = Path(__file__).resolve().parent
SOURCE_NAMES = ('contracts.py', 'canonical.py', 'oracle.py', 'dataset.py', 'budget.py',
                'search.py', 'storage.py', 'run.py', 'verify_saved.py', 'test_proof_search.py',
                'README.md', 'EXPERIMENT_DESIGN.md')

def read_json(path):
    return strict_json(Path(path).read_text('utf-8'))

def write_new(path, value):
    with Path(path).open('xb') as f:
        f.write(canonical_bytes(value))

def atomic_progress(folder, value):
    path = folder / ('progress-' + uuid.uuid4().hex + '.tmp')
    write_new(path, value)
    os.replace(path, folder / 'progress.json')

def sources():
    return {name: hashlib.sha256((HERE / name).read_bytes()).hexdigest() for name in SOURCE_NAMES}

def snapshot(folder):
    dest = folder / 'sources'
    dest.mkdir()
    for name in SOURCE_NAMES:
        with (dest / name).open('xb') as f:
            f.write((HERE / name).read_bytes())

def check_sources(folder, context):
    require(context['sources'] == sources(), 'current_source_identity')
    require({p.name for p in (folder / 'sources').iterdir()} == set(SOURCE_NAMES), 'source_inventory')
    for name in SOURCE_NAMES:
        require((folder / 'sources' / name).read_bytes() == (HERE / name).read_bytes(), 'saved_source_identity')

def read_events(folder):
    path = folder / 'events.jsonl'
    require(path.is_file(), 'missing_events')
    raw = path.read_bytes()
    require(not raw or raw.endswith(b'\n'), 'partial_event_line')
    return [strict_json(line) for line in raw.decode('utf-8').splitlines()]
