"""Structural IDs are injected by code; body strings always encode as bytes."""
import re
from common import require,integer,digest
PAD=0;BOS=257;USER=258;ASSISTANT=259;CERT=260;ANSWER=261;EOS=262
MODES={'direct':263,'brief':264,'audit':265};VOCAB=266
IDENTITY=digest({'version':1,'bytes':'utf8 byte+1','pad':PAD,'bos':BOS,'user':USER,'assistant':ASSISTANT,'certificate':CERT,'answer':ANSWER,'eos':EOS,'modes':MODES})
KEYS=['D0.F','D0.G','D1.F','D1.G']
def encode(text):
 require(type(text) is str,'Text required');return [b+1 for b in text.encode('utf8',errors='strict')]
def decode(ids):
 require(all(integer(i,1,256) for i in ids),'Expected byte IDs');return bytes(i-1 for i in ids).decode('utf8',errors='strict')
def prompt(text,mode):
 require(mode in MODES,'Unknown mode');return [BOS,USER,*encode(text),MODES[mode],ASSISTANT]
def answer_valid(s):
 pieces=s.split(',')
 return 1<=len(pieces)<=2 and all(p=='NA' or re.fullmatch(r'-?(0|[1-9][0-9]*)',p) is not None and p!='-0' and -23<=int(p)<=23 for p in pieces)
def certificate_valid(s,mode):
 if mode=='direct':return s==''
 if mode=='brief':
  if s=='U=-':return True
  if not re.fullmatch(r'U=e[1-8](,e[1-8])*',s):return False
  ids=[int(x[1:]) for x in s[2:].split(',')];return ids==sorted(set(ids))
 if mode=='audit':
  parts=s.split(';R=')
  if len(parts)!=2 or not parts[0].startswith('S='):return False
  slots=parts[0][2:].split(',')
  if len(slots)!=4:return False
  for key,item in zip(KEYS,slots):
   if not re.fullmatch(re.escape(key)+r':(-|e[1-8])',item):return False
  if parts[1]=='-':return True
  if not re.fullmatch(r'e[1-8]>e[1-8](,e[1-8]>e[1-8])*',parts[1]):return False
  ps=[tuple(int(x[1:]) for x in pair.split('>')) for pair in parts[1].split(',')]
  return all(a>b for a,b in ps) and [a for a,b in ps]==sorted(set(a for a,b in ps)) and len({b for a,b in ps})==len(ps)
 return False
def target(certificate,answer,mode):
 require(certificate_valid(certificate,mode),'Certificate syntax');require(answer_valid(answer),'Answer syntax');return [CERT,*encode(certificate),ANSWER,*encode(answer),EOS]
def parse(ids,mode,partial=False):
 require(mode in MODES and isinstance(ids,list),'Protocol input')
 require(all(integer(i,1,VOCAB-1) for i in ids),'Token range/PAD')
 if not ids:
  require(partial,'Empty output');return {'status':'pending'}
 require(ids[0]==CERT,'Output must start CERT');stage='certificate';cert=[];ans=[];done=False
 for token in ids[1:]:
  require(not done,'Trailing after EOS')
  if stage=='certificate':
   if token==ANSWER:
    require(certificate_valid(decode(cert),mode),'Certificate syntax');stage='answer'
   else:require(integer(token,1,256),'Unexpected certificate structure');cert.append(token)
  else:
   if token==EOS:require(answer_valid(decode(ans)),'Answer syntax');done=True
   else:require(integer(token,1,256),'Unexpected answer structure');ans.append(token)
 if not done:
  require(partial,'Missing ANSWER/EOS');return {'status':'pending','stage':stage}
 return {'status':'complete','certificate':decode(cert),'answer':decode(ans)}
