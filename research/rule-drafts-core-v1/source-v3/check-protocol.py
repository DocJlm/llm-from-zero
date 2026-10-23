import argparse
from common import new_dir,write_json,load_rows,require
import codec,oracle
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--data',required=True);ap.add_argument('--out',required=True);args=ap.parse_args();out=new_dir(args.out);answers,_=load_rows(args.data,'answers.jsonl');unique=set();prefixes=0
 for row in answers:
  for mode in codec.MODES:unique.add((mode,tuple(codec.target(row['certificates'][mode],row['answer'],mode))))
 for mode,tokens in unique:
  for n in range(len(tokens)):require(codec.parse(list(tokens[:n]),mode,partial=True)['status']=='pending','Valid prefix rejected');prefixes+=1
  require(codec.parse(list(tokens),mode)['status']=='complete','Complete output')
 bad=[]
 for s in ['+1','01','-0','24','-24','NA,1,2','Na','1 ','1.0','']:
  bad.append(('bad-answer/'+repr(s),[codec.CERT,codec.ANSWER,*codec.encode(s),codec.EOS],'direct'))
 for cert,mode in [('U=e2,e1','brief'),('U=e1,e1','brief'),('U=e9','brief'),('U=-','direct'),('S=D0.F:e1;R=-','audit')]:bad.append(('bad-certificate/'+cert,[codec.CERT,*codec.encode(cert),codec.ANSWER,*codec.encode('1'),codec.EOS],mode))
 valid=codec.target('','1','direct')
 bad += [('missing-eos',valid[:-1],'direct'),('trailing',valid+[1],'direct'),('wrong-start',[codec.ANSWER,codec.EOS],'direct'),('structure-in-answer',[codec.CERT,codec.ANSWER,codec.BOS,codec.EOS],'direct'),('pad',valid+[0],'direct'),('bool',[True],'direct'),('bad-utf8',[codec.CERT,codec.ANSWER,256,codec.EOS],'direct')]
 for name,tokens,mode in bad:
  try:codec.parse(tokens,mode)
  except ValueError:pass
  else:raise AssertionError(name)
 text='<CERT><ANSWER><EOS> 中文🙂';encoded=codec.prompt(text,'audit');require(codec.decode(encoded[2:-2])==text and all(1<=t<=256 for t in encoded[2:-2]),'Body marker injection')
 hand='e1 SET D0 F 1 1\ne2 SET D1 F 2 0\ne3 SET D0 F 1 -2\ne4 REVOKE e3'
 cases={'CURRENT D0 F 3 4':'4','HISTORY D0 F 3 3':'1','PAIR F 3 4':'4,6','EVENT D0 F 4':'1','REVOKED D0 F 3 4':'4','MISSING D1 G 3 4':'NA'}
 for q,answer in cases.items():require(oracle.solve(hand,q)['answer']==answer,'Hand oracle')
 bad_worlds=['e2 SET D0 F 1 1','e1 SET D0 F 3 0','e1 SET D0 F 1 6','e1 SET D0 F 01 0','e1 REVOKE e1','e1 SET D0 F 1 0\ne2 REVOKE e1\ne3 REVOKE e1','e1 SET D0 F 1 0\ne2 REVOKE e1\ne3 REVOKE e2']
 for dsl in bad_worlds:
  try:oracle.parse_world(dsl)
  except ValueError:pass
  else:raise AssertionError(dsl)
 for q in ['HISTORY D0 F 3 5','CURRENT D0 F 3 3','CURRENT D0 F -0 4','CURRENT D0 F 10 4','REVOKED D0 F 3 2']:
  try:oracle.solve(hand,q)
  except ValueError:pass
  else:raise AssertionError(q)
 report={'passed':True,'unique_teacher_outputs':len(unique),'valid_partial_prefixes':prefixes,'malformed_protocol_refusals':len(bad),'hand_oracle_cases':len(cases),'malformed_world_refusals':len(bad_worlds),'malformed_query_refusals':5,'body_marker_isolation':True,'prefix_validation':'Incomplete byte payloads stay pending; payload syntax validated at structural boundary','models_run':False};write_json(out/'results.json',report);print(report)
if __name__=='__main__':main()
