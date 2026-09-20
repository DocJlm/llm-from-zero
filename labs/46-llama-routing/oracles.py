"""Scalar/list oracles: no Torch import and no calls into lab mechanisms."""
import math


def mm(a,b):
    return [[sum(x*y for x,y in zip(row,col)) for col in zip(*b)] for row in a]


def expert(x,a,b,c,bias=0.):
    first=mm([x],a)[0];second=mm([x],b)[0]
    hidden=[u/(1+math.exp(-u))*v for u,v in zip(first,second)]
    return [v+bias for v in mm([hidden],c)[0]]


def routed(x,r,a,b,c,k=1):
    answer=[]
    for row in x:
        scores=mm([row],r)[0]
        chosen=sorted(range(len(scores)),key=lambda e:(-scores[e],e))[:k]
        out=[.25*v for v in row]
        for e in chosen:
            g=1/(1+math.exp(-scores[e]))
            y=expert([g*v for v in row],a[e],b[e],c[e])
            out=[u+v for u,v in zip(out,y)]
        answer.append(out)
    return answer


def attention(q,k,v,qpos,kpos,kind='chunk',chunk=3):
    answer=[]
    for row,p in zip(q,qpos):
        allowed=[]
        for j,s in enumerate(kpos):
            if s>p:continue
            if kind=='chunk' and s//chunk!=p//chunk:continue
            if kind=='sliding' and s<=p-chunk:continue
            allowed.append(j)
        if not allowed:raise ValueError('no keys')
        z=[sum(a*b for a,b in zip(row,k[j]))/math.sqrt(len(row)) for j in allowed]
        ex=[math.exp(a-max(z)) for a in z];den=sum(ex)
        answer.append([sum(w*v[j][d]/den for j,w in zip(allowed,ex)) for d in range(len(v[0]))])
    return answer
