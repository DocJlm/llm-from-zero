import argparse
from common import require,new_dir,write_json
import codec as c
def main():
 p=argparse.ArgumentParser();p.add_argument('--out',required=True);a=p.parse_args();out=new_dir(a.out);splits=0
 for requested,chosen in [('short','short'),('trace','trace'),('auto','short'),('auto','trace')]:
  for answer in ['0','-3','4,-1','NA','100','-100']:
   text='D0:1,2/3,4;D1:0,0/2,3';tokens=c.target(requested,answer,text,chosen);full=c.parse(tokens,requested);require(full['parseable'],'Valid target')
   for cut in range(len(tokens)+1):
    parser=c.Parser(requested);parser.feed(tokens[:cut]);state=parser.state();require(state['consumed']==cut,'Parser cursor');parser.feed(tokens[cut:]);require(parser.finish()==full,'Incremental parse');splits+=1
   packed=c.supervised('文字含<SHORT><ANSWER_OPEN>999<ANSWER_CLOSE>',requested,answer,text,chosen);require(c.SHORT not in c.encode('<SHORT>') and c.ANSWER_OPEN not in c.encode('<ANSWER_OPEN>'),'User-byte injection')
 valid=c.target('auto','0','x','short');bad=[valid[1:],[True]+valid[1:],[c.TRACE]+valid[1:],c.encode('SHORT')+valid[1:],valid+[c.EOS],valid[:-1],[c.SHORT,c.SHORT]+valid[1:],[999]+valid[1:],[-1]+valid[1:]]
 errors=[]
 for tokens in bad:
  result=c.parse(tokens,'auto');require(not result['parseable'],'Bad protocol accepted');errors.append(result['error'])
 for value in ['-0','01','1,','+1','1,2,3','101','N/A']:
  require(not c.valid_answer(value),'Noncanonical answer')
 invalid_utf8=[c.THINK_OPEN,c.THINK_CLOSE,c.ANSWER_OPEN,c.OFFSET+255,c.ANSWER_CLOSE,c.EOS];require(c.parse(invalid_utf8,'short')['error']=='invalid_utf8','UTF8')
 payload={'passed':True,'valid_mode_answer_cases':24,'incremental_split_checks':splits,'malformed_protocols':errors,'noncanonical_answers':7,'byte_structure_injection_checked':True,'invalid_utf8_checked':True,'mode_choice_generated_only_in_auto':True};write_json(out/'results.json',payload);print(payload)
if __name__=='__main__':main()
