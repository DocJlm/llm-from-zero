"""Observe actual Python opens in declared data/work roots, not an OS sandbox."""
from pathlib import Path
from contextlib import contextmanager
import contextvars,os,sys

ACTIVE=contextvars.ContextVar('beat153_reads',default=None)
def _hook(event,args):
    guard=ACTIVE.get()
    if event!='open' or guard is None or isinstance(args[0],int):return
    if not isinstance(args[0],(str,bytes,os.PathLike)):return
    path=Path(os.fsdecode(args[0])).resolve();mode,flags=args[1:3]
    if not any(path.is_relative_to(root) for root in guard.roots):return
    writing=(isinstance(mode,str) and any(c in mode for c in 'wax+')) or (isinstance(flags,int) and bool(flags&(os.O_WRONLY|os.O_RDWR|os.O_CREAT|os.O_TRUNC)))
    output=any(path.is_relative_to(root) for root in guard.outputs)
    allowed=output or (not writing and path in guard.allowed)
    guard.events.append({'path':str(path),'write':bool(writing),'allowed':bool(allowed),'phase':guard.phase})
    if not allowed:raise PermissionError('Lab153 file boundary: '+str(path))
sys.addaudithook(_hook)

class Gate:
    def __init__(self,roots,allowed=(),outputs=()):
        self.roots=[Path(p).resolve() for p in roots];self.allowed={Path(p).resolve() for p in allowed};self.outputs=[Path(p).resolve() for p in outputs];self.events=[];self.phase='preflight'
    def permit(self,paths):self.allowed.update(Path(p).resolve() for p in paths)
    @contextmanager
    def active(self,phase=None):
        old=self.phase
        if phase:self.phase=phase
        token=ACTIVE.set(self)
        try:yield self
        finally:ACTIVE.reset(token);self.phase=old
