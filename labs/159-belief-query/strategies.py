"""Analytic strategies. This module never accepts a task id or private world."""
from functools import lru_cache
from common import TOKEN_ID

def bounds(intervals,marked):
    return (sum(x[0]for x in intervals),sum(x[1]for x in intervals),
            sum(x[0]for x,m in zip(intervals,marked)if m),sum(x[1]for x,m in zip(intervals,marked)if m))
def support(intervals,marked,T,K):
    L,U,LM,UM=bounds(intervals,marked)
    if U<=T and LM>=K:return 'PASS'
    if UM<K or L+max(0,K-LM)>T:return 'FAIL'
    return 'UNRESOLVED'
@lru_cache(maxsize=200000)
def minimax(intervals,marked,T,K):
    if support(intervals,marked,T,K)!='UNRESOLVED':return (0,None)
    choices=[]
    for i,(low,high)in enumerate(intervals):
        if low==high:continue
        depth=1+max(minimax(intervals[:i]+((v,v),)+intervals[i+1:],marked,T,K)[0]for v in range(low,high+1))
        choices.append((depth,i))
    return min(choices)
def choose(view,strategy='minimax',thought_mode='none'):
    intervals=tuple(tuple(x)for x in view['intervals']);marked=tuple(view['marked'])
    T=view['total_limit'];K=view['marked_minimum'];known=support(intervals,marked,T,K)
    unresolved=[i for i,(low,high)in enumerate(intervals)if low!=high]
    if strategy=='guess':action=['ANSWER','PASS','EOS']
    elif (strategy!='all'and known!='UNRESOLVED')or not unresolved:action=['ANSWER',known,'EOS']
    elif view['remaining_queries']==0:action=['ANSWER','UNKNOWN','EOS']
    else:
        index=minimax(intervals,marked,T,K)[1]if strategy=='minimax'else unresolved[0]
        action=['OPEN','I'+str(index),'EOS']
    if thought_mode=='bounds':action=['THINK','BOUNDS',*['N'+str(x)for x in bounds(intervals,marked)],'ENDTHINK',*action]
    return [TOKEN_ID[x]for x in action]
