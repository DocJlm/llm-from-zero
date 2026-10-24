import argparse,json,copy,subprocess,sys
from pathlib import Path
from common import new_dir,read_rows,read_json,write_rows,write_json
import scoring
p=argparse.ArgumentParser();p.add_argument('--data',required=True);p.add_argument('--out',required=True);a=p.parse_args();out=new_dir(a.out);cases=[]
cells=[['BETA','07'],['ALFA','01'],['GAMA','12'],['NOVA','34'],['RIVA','55'],['SORA','99']]
def text(cs,mode):return '|'.join('_' if x is None else '?' if x=='?' else x+' '+q for x,q in cs) if mode=='READ' else json.dumps([[i//3,i%3,*c] for i,c in enumerate(cs)],separators=(',',':'))
def tokens(s):return [ord(c)+8 for c in s]+[5]
def ref(cs,mode,variant='normal',index=0):return {'cells':cs,'answer':text(cs,mode),'variant':variant,'operation':{'index':index}}
def check(name,ok):assert ok,name;cases.append(name)
for mode in ['READ','CELLS']:
    r=ref(cells,mode);m=scoring.one(tokens(r['answer']),mode,r);check('perfect_'+mode,m['card_correct'] and m['cell_correct']==6 and m['edit_distance']==0)
    swapped=copy.deepcopy(cells);swapped[0],swapped[1]=swapped[1],swapped[0];m=scoring.one(tokens(text(swapped,mode)),mode,r);check('swapped_positions_'+mode,m['protocol_ok'] and m['cell_correct']==4 and not m['card_correct'])
    wrong=copy.deepcopy(cells);wrong[0][1]='70';m=scoring.one(tokens(text(wrong,mode)),mode,r);check('quantity_and_label_separate_'+mode,m['label_correct']==6 and m['quantity_correct']==5 and m['cell_correct']==5)
    m=scoring.one(tokens(r['answer'])[:-1],mode,r);check('missing_EOS_'+mode,not m['protocol_ok'] and m['cell_correct']==0)
    m=scoring.one([],mode,r);check('missing_answer_'+mode,not m['protocol_ok'] and m['cell_correct']==0 and m['edit_distance']==len(r['answer']))
    changed=copy.deepcopy(cells);changed[0][0]='BXTA';r=ref(changed,mode,'word-edit');m=scoring.one(tokens(text(cells,mode)),mode,r,cells);check('reverted_to_familiar_word_'+mode,m['modified_category']=='original_value' and m['cell_correct']==5)
    m=scoring.one(tokens(r['answer']),mode,r,cells);check('faithful_changed_word_'+mode,m['modified_category']=='correct' and m['cell_correct']==6)
    for marker in [None,'?']:
        special=copy.deepcopy(cells);special[0]=[marker,None];r=ref(special,mode);m=scoring.one(tokens(r['answer']),mode,r);key='blank' if marker is None else 'occluded';check('special_'+key+'_'+mode,m['specials'][key]=={'tp':1,'fp':0,'fn':0})
        m=scoring.one(tokens(text(cells,mode)),mode,r);check('hallucinated_'+key+'_'+mode,m['cell_correct']==5 and m['specials'][key]['fn']==1)
r=ref(cells,'CELLS');bad=json.loads(r['answer']);bad[1][:2]=bad[0][:2];check('duplicate_coordinates_rejected',not scoring.one(tokens(json.dumps(bad,separators=(',',':'))),'CELLS',r)['protocol_ok'])
bad=json.loads(r['answer']);bad[0][3]=7;check('leading_zero_numeric_rejected',not scoring.one(tokens(json.dumps(bad,separators=(',',':'))),'CELLS',r)['protocol_ok'])
check('extra_text_rejected',not scoring.one(tokens(r['answer']+' done'),'CELLS',r)['protocol_ok'])
root=Path(a.data);pub=read_rows(root/'public/test.jsonl')[:2];answers={r['request_id']:r for r in read_rows(root/'private/test.jsonl')};write_json(out/'requests.json',[p['request_id'] for p in pub]);write_rows(out/'fixtures.jsonl',[{'request_id':pub[0]['request_id'],'mode':pub[0]['mode'],'tokens':tokens(answers[pub[0]['request_id']]['answer'])}])
cmd=[sys.executable,'-B','-X','utf8',str(Path(__file__).with_name('evaluate.py')),'--data',str(root),'--predictions',str(out/'fixtures.jsonl'),'--out',str(out/'evaluation')]
run=subprocess.run(cmd,capture_output=True,text=True,encoding='utf8');(out/'evaluation.log').write_text(run.stdout+run.stderr,encoding='utf8');assert run.returncode==0,run.stderr
evaluation=read_json(out/'evaluation/result.json');check('missing_prediction_remains_in_CLI_denominator',evaluation['missing_predictions']==1 and evaluation['all']['requests']==2 and evaluation['all']['cell_correct']==6 and evaluation['all']['cell_denominator']==12)
write_json(out/'result.json',{'passed':True,'checks':cases,'checks_count':len(cases),'synthetic_fixtures_only':True,'neural_calls':0,'CLI_missing_prediction_fixture':True});print({'passed':True,'checks':len(cases)})
