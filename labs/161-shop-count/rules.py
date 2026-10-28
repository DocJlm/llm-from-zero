"""Deterministic baselines consume token lists only, never answer/world metadata."""
from common import BASELINES,require
def predict(tokens,baseline):
 require(baseline in BASELINES,'unknown rule')
 n=(len(tokens)-9)//2;query=tokens[-3]-3;predicate=tokens[-2]-8
 if baseline=='wrong-zone':query=1-query
 if baseline=='always-open':predicate=0
 start=2 if query==0 else n+4
 values=tokens[start:start+n]
 if baseline=='first-half':values=values[:n//2]
 total=0
 for token in values:
  value=token-12;open_flag=value//2;parcel=value%2
  if predicate==0:total+=open_flag
  elif predicate==1:total+=parcel
  elif predicate==2:total+=open_flag*parcel
  else:total+=(open_flag+parcel)%2
 return 16+total
