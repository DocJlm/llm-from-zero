"""Observe adopted Python data/output opens. This is not an OS sandbox."""
from pathlib import Path
from contextlib import contextmanager
import contextvars, os, sys

ACTIVE = contextvars.ContextVar('boat152_read_scope', default=None)

def _hook(event, args):
    active = ACTIVE.get()
    if event != 'open' or active is None or isinstance(args[0], int):
        return
    if not isinstance(args[0], (str, bytes, os.PathLike)):
        return
    owner, role, allowed, ids = active
    path = Path(os.fsdecode(args[0])).resolve()
    if not path.is_relative_to(owner.root):
        return
    mode, flags = args[1:3]
    writing = (isinstance(mode, str) and any(c in mode for c in 'wax+')) or (
        isinstance(flags, int) and bool(flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC)))
    ok = path in allowed and not writing
    owner.events.append({'role': role, 'request_ids': list(ids),
                         'path': path.relative_to(owner.root).as_posix(),
                         'allowed': ok, 'write': bool(writing)})
    if not ok:
        raise PermissionError('Lab152 read boundary: ' + path.relative_to(owner.root).as_posix())

sys.addaudithook(_hook)

class Audit:
    def __init__(self, root):
        self.root = Path(root).resolve()
        self.events = []

    @contextmanager
    def scope(self, role, allowed, ids=()):
        token = ACTIVE.set((self, role, {Path(p).resolve() for p in allowed}, tuple(ids)))
        try:
            yield
        finally:
            ACTIVE.reset(token)
