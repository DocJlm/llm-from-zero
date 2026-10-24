"""Scoped Python open-event audit for adopted data paths, not an OS sandbox."""
from pathlib import Path
from contextlib import contextmanager
import contextvars,sys,os
ACTIVE=contextvars.ContextVar('lab151_read_scope',default=None)
def _hook(event,args):
    scope=ACTIVE.get()
    if event!='open' or scope is None or isinstance(args[0],int):return
    raw=args[0]
    if not isinstance(raw,(str,bytes,os.PathLike)):return
    p=Path(os.fsdecode(raw)).resolve();owner,role,allowed,ids=scope
    names=[name+'/'+p.relative_to(root).as_posix() for name,root in owner.roots.items() if p==root or root in p.parents]
    if not names:return
    mode=args[1];flags=args[2];writing=(isinstance(mode,str) and any(c in mode for c in 'wax+')) or (isinstance(flags,int) and bool(flags&(os.O_WRONLY|os.O_RDWR|os.O_CREAT|os.O_TRUNC)))
    ok=p in allowed and not writing;owner.events.append({'role':role,'request_ids':list(ids),'path':names[0],'allowed':ok,'write':writing})
    if not ok:raise PermissionError('Lab151 data access denied: '+names[0])
sys.addaudithook(_hook)
class Audit:
    def __init__(self,data,views):self.roots={'data':Path(data).resolve(),'views':Path(views).resolve()};self.events=[]
    @contextmanager
    def scope(self,role,allowed,ids=()):
        allowed={Path(x).resolve() for x in allowed};token=ACTIVE.set((self,role,allowed,tuple(ids)))
        try:yield
        finally:ACTIVE.reset(token)
