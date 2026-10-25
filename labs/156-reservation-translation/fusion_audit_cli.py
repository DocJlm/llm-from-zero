from pathlib import Path
import argparse,json
from reservation_io import Vocabulary,read_jsonl,tokenize
from reservation_candidates import align_candidates
from reservation_fusion_io import fusion_prompt
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for name in ['inputs','candidates','vocabulary','out']:p.add_argument('--'+name,required=True)
    p.add_argument('--input-limit',type=int,default=2048);a=p.parse_args()
    vocab=Vocabulary(json.loads(Path(a.vocabulary).read_text('utf8'))['tokens']);inputs=read_jsonl(a.inputs);records=align_candidates(inputs,read_jsonl(a.candidates))
    lengths=[];unknown=0
    for row,record in zip(inputs,records):
        text=fusion_prompt(row,record);tokens=tokenize(text);vocab.encode(text,a.input_limit);lengths.append(len(tokens)+1);unknown+=sum(t not in vocab.to_id for t in tokens)
    if not lengths:raise ValueError('empty fusion input list')
    report={'passed':True,'rows':len(lengths),'max_input_with_EOS':max(lengths),'input_limit':a.input_limit,'unknown_input_pieces':unknown,
            'vocabulary_extended':False,'truth_read':False,'model_forward':0}
    with Path(a.out).open('x',encoding='utf8',newline='\n') as f:json.dump(report,f,ensure_ascii=False,indent=2);f.write('\n')
    print(json.dumps(report))
