"""Independent scalar teaching arithmetic. No trained model, network or audio."""
import math
from common import require,number,integer
def affine(mu,sigma,a,b):
    require(all(number(x) for x in [mu,sigma,a,b]) and sigma>0 and a!=0,'Finite positive sigma andnonzero scale required');mean=a*mu+b;var=(a*sigma)**2;return {'mean':mean,'variance':var,'KL':.5*(mean*mean+var-1-math.log(var))}
def normal_log(x,mu,sigma):return -.5*((x-mu)/sigma)**2-math.log(sigma)-.5*math.log(2*math.pi)
def integrate(fn,lo,hi,n=2000):
    require(integer(n,2) and n%2==0 and hi>lo,'Invalid Simpson grid');step=(hi-lo)/n;return step/3*math.fsum((1 if i in [0,n] else 4 if i%2 else 2)*fn(lo+i*step) for i in range(n+1))
def cosine(a,b):
    require(type(a) is list and type(b) is list and len(a)==len(b)>0 and all(number(x) for x in a+b),'Invalid vector shape/type');aa=math.fsum(x*x for x in a);bb=math.fsum(x*x for x in b);require(aa>0 and bb>0,'Zero norm');return math.fsum(x*y for x,y in zip(a,b))/math.sqrt(aa*bb)
def error_rates(rows):
    require(type(rows) is list and bool(rows) and all(type(r) is dict and set(r)=={'errors','reference_tokens'} and integer(r['errors']) and integer(r['reference_tokens'],1) for r in rows),'Invalid error counts or empty reference');return {'micro':sum(r['errors'] for r in rows)/sum(r['reference_tokens'] for r in rows),'macro':sum(r['errors']/r['reference_tokens'] for r in rows)/len(rows)}
MODELS=['speech-2.8-hd','speech-2.8-turbo','speech-2.6-hd','speech-2.6-turbo','speech-02-hd','speech-02-turbo','speech-01-hd','speech-01-turbo']
def effective_normalization(model,stream,requested):
    require(model in MODELS and type(stream) is bool and requested in ['basic','quality'],'Unsupported documented request');return 'quality' if requested=='quality' and not stream and model in MODELS[:4] else 'basic'
