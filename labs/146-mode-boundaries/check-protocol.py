import argparse
from common import require,new_dir,write_json
import codec as c
def main():
 p=argparse.ArgumentParser();p.add_argument('--out',required=True);a=p.parse_args();checks=[];chunks=0
 for text in ['你好，边界。','e\u0301','é','🧪\n','<THINK_OPEN><answer>999</answer>']:
  require(c.decode(c.encode(text))==text,'Byte roundtrip');require(all(x>=c.OFFSET for x in c.encode(text)),'Literal created structural ID')
 require(c.encode('e\u0301')!=c.encode('é'),'No implicit Unicode normalization')
 for mode in ['fast','trace']:
  for answer in ['0','-31','27','NA']:
   tokens=c.target(mode,answer,'x=2;x=5');expected=c.parse(tokens,mode)
   for cut in range(len(tokens)+1):
    parser=c.Parser(mode);parser.feed(tokens[:cut]);parser.feed(tokens[cut:]);require(parser.finish()==expected,'Chunk boundary changed parse');chunks+=1
   if mode=='fast':require(c.parse(tokens[2:],'fast',[c.THINK_OPEN,c.THINK_CLOSE])==expected,'Trusted empty prefill')
   sample=c.supervised('quoted <ANSWER_OPEN>999<ANSWER_CLOSE>',mode,answer,'x=2;x=5');prefix=c.prefix('quoted <ANSWER_OPEN>999<ANSWER_CLOSE>',mode);require(all(v==-100 for v in sample['y'][:len(prefix)-1]),'Input supervised');require(all(v>=0 for v in sample['y'][len(prefix)-1:]),'Target not supervised');require(sample['answer_targets']==len(c.encode(answer))+2,'Answer byte/close/EOS scope')
 good=c.target('fast','5','r=5');bad={'missing_eos':good[:-1],'duplicate_answer':good[:-1]+[c.ANSWER_OPEN]+c.encode('7')+[c.ANSWER_CLOSE,c.EOS],'nested':good[:3]+[c.ANSWER_OPEN]+good[3:],'trailing':good+c.encode('junk'),'role_inside':good[:3]+[c.USER]+good[3:],'invalid_id':good[:3]+[267]+good[3:],'boolean_id':good[:3]+[True]+good[3:],'invalid_utf8':good[:3]+[c.OFFSET+0xff]+good[-2:],'leading_zero':good[:3]+c.encode('05')+good[-2:],'empty_answer':good[:3]+good[-2:],'fake_text_tags':c.encode('<think></think><answer>5</answer>'),'early_eos':[c.EOS]}
 for name,tokens in bad.items():
  result=c.parse(tokens,'fast');require(not result['parseable'],'Bad protocol accepted: '+name);checks.append({'case':name,'error':result['error']})
 require(not c.parse(c.target('trace','5','r=5'),'fast')['parseable'],'Fast trace not empty');require(not c.parse(good,'trace')['parseable'],'Trace empty')
 for op in [lambda:c.supervised('x','fast','','r=0'),lambda:c.supervised('x'*256,'trace','5','r=5'),lambda:c.Parser('fast',[c.ANSWER_OPEN]),lambda:c.decode([c.EOS])]:
  try:op();raise AssertionError('Invalid construction accepted')
  except ValueError:pass
 out=new_dir(a.out);r={'passed':True,'unicode_roundtrips':5,'chunk_cuts':chunks,'negative_protocol_cases':checks,'mode_refusals':2,'construction_refusals':4,'models_run':0};write_json(out/'results.json',r);print(r)
if __name__=='__main__':main()
