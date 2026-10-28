"""Independent grammar parser and explicit-set truth; does not import generator/rules."""
from common import require,integer
MEMBERS=[{2,3},{1,3},{3},{1,2}]
def interpret(tokens):
 require(type(tokens) is list and 17<=len(tokens)<=41,'token sequence length/type')
 for t in tokens:integer(t,0,32,'token')
 require(tokens[0:2]==[1,3],'BOS/zone0 prefix')
 at=2;zones=[];positions=[]
 for zone in [0,1]:
  if zone==1:require(tokens[at]==4,'zone1 marker');at+=1
  values=[];where=[]
  while at<len(tokens) and 12<=tokens[at]<=15:
   values.append(tokens[at]-12);where.append(at);at+=1
  require(values and at<len(tokens) and tokens[at]==5,'zone fields/SEP');at+=1
  zones.append(values);positions.append(where)
 require(len(zones[0])==len(zones[1]) and len(zones[0]) in [4,8,12,16],'zone lengths')
 require(tokens[at]==6 and len(tokens)==at+4,'query suffix length/ASK')
 integer(tokens[at+1],3,4,'query zone');integer(tokens[at+2],8,11,'predicate');require(tokens[at+3]==7,'ANS')
 query=tokens[at+1]-3;predicate=tokens[at+2]-8
 counts=[sum(value in MEMBERS[predicate] for value in zone) for zone in zones]
 count=counts[query]
 return {'N':len(zones[0]),'query_zone':query,'predicate':predicate,'zone_counts':counts,'count':count,'answer_token':16+count,
         'zones':zones,'flag_positions':positions}
def answer(tokens):
 x=interpret(tokens)
 return {k:x[k] for k in ['N','query_zone','predicate','zone_counts','count','answer_token']}
