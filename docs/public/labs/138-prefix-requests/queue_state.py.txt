"""Virtual event queue with explicit version updates/broadcast delay and JSON restore."""
import json

class Queue:
    def __init__(self,n,window,updates=1,broadcast_delay=0):
        if any(type(x) is not int for x in [n,window,updates,broadcast_delay]) or not 1<=window<=n or updates<1 or broadcast_delay<0:
            raise ValueError('invalid virtual queue settings')
        self.n=n;self.window=window;self.updates=updates;self.delay=broadcast_delay
        self.active={i:{'ready':10000 if i==n-1 else 1,'version':0} for i in range(n)}
        self.next_id=n;self.time=0;self.version=0;self.rows=[]
    def step(self):
        head=min(self.active);eligible=[i for i in self.active if i<head+self.window]
        ready=[i for i in eligible if self.active[i]['ready']<=self.time]
        if not ready:
            self.time=min(self.active[i]['ready'] for i in eligible)
            ready=[i for i in eligible if self.active[i]['ready']<=self.time]
        chosen=min(ready,key=lambda i:(self.active[i]['ready'],i));old=self.active.pop(chosen)
        row={'id':chosen,'virtual_time':self.time,'oldest':head,'offset':chosen-head,'version_before_update':self.version,'rollout_version':old['version'],'lag':self.version-old['version']}
        self.rows.append(row);self.version+=self.updates
        self.active[self.next_id]={'ready':self.time+1,'version':max(0,self.version-self.delay)};self.next_id+=1
        return row
    def state(self):
        return {'n':self.n,'window':self.window,'updates':self.updates,'broadcast_delay':self.delay,'active':self.active,'next_id':self.next_id,'virtual_time':self.time,'version':self.version,'consumed':self.rows}
    @classmethod
    def restore(cls,state):
        q=cls(state['n'],state['window'],state['updates'],state['broadcast_delay'])
        # Replay is deliberately cheap here; it validates all saved scheduler fields.
        for _ in state['consumed']:q.step()
        if json.dumps(q.state(),sort_keys=True)!=json.dumps({**state,'active':{int(k):v for k,v in state['active'].items()}},sort_keys=True):
            raise ValueError('inconsistent queue checkpoint')
        return q

def check_queue():
    rows=[]
    for n in range(1,10):
        for window in range(1,n+1):
            q=Queue(n,window)
            for _ in range(7):q.step()
            restored=Queue.restore(json.loads(json.dumps(q.state())))
            for _ in range(4*n+4):assert q.step()==restored.step()
            assert q.state()==restored.state()
            held=next(r for r in q.rows if r['id']==n-1)
            assert held['lag']==n+window-2
            rows.append({'slots':n,'window':window,'lag':held['lag'],'JSON_restore_exact':True})
    variants=[]
    for updates,delay in [(1,0),(2,0),(1,3),(2,3)]:
        q=Queue(8,4,updates,delay)
        for _ in range(40):q.step()
        held=next(r for r in q.rows if r['id']==7)
        assert held['lag']==updates*10
        variants.append({'updates_per_consumption':updates,'broadcast_delay_versions':delay,'held_lag':held['lag'],'max_lag':max(r['lag'] for r in q.rows),'first12':q.rows[:12]})
    bad=json.loads(json.dumps(q.state()));bad['version']+=1
    try:Queue.restore(bad)
    except ValueError:pass
    else:raise AssertionError('accepted corrupted queue state')
    return {'cases':rows,'changed_update_broadcast_examples':variants,'corrupt_checkpoint_rejected':True,'times_are_virtual_not_measured':True}
