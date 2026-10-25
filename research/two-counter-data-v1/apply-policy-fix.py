from pathlib import Path
R=Path(__file__).resolve().parents[2];L=R/'labs/158-two-counter';D=Path(__file__).parent
def edit(path,changes):
    text=path.read_text(encoding='utf8')
    for old,new in changes:
        assert old in text,(path,old);text=text.replace(old,new)
    path.write_text(text,encoding='utf8',newline='\n')
edit(L/'test_counter.py',[
 ("score_one(task(),out)","score_one(task(),out,out['policy'])"),
 ("score_one(task(),run_producer(task(),policy('S',2),oracle_producer(task())))","score_one(task(),run_producer(task(),policy('S',2),oracle_producer(task())),policy('S',2))"),
 ("    def test_13_policy_definitions(self):","""    def test_requested_policy_cannot_be_relabelled(self):
        requested=policy('S',16)
        response=run_producer(task(),requested,oracle_producer(task()))
        self.assertTrue(score_one(task(),response,requested)['success'])
        self.assertFalse(score_one(task(),response)['success'])  # Default request is U, never inferred from output.
        for forged in [policy('U'),policy('S',64),policy('S',16,256)]:
            altered=copy.deepcopy(response);altered['policy']=forged
            checked=score([task()],[altered],requested)
            self.assertEqual(checked['successes'],0)
            self.assertEqual(checked['details'][0]['error'],'requested policy mismatch')
            self.assertEqual(checked['expected_policy'],requested)

    def test_13_policy_definitions(self):""")])
edit(D/'audit-data.py',[
 ("r=score_one(task,trunc);","r=score_one(task,trunc,policy('H',max_new_tokens=4));"),
 ("data=L/'data-v1';", """# Repeated audit preserves byte-identical data and input contracts; only the v2 audit result is new.
original_write_json,original_write_jsonl=write_json,write_jsonl
def write_json(path,obj):
    if Path(path).exists():assert json.loads(Path(path).read_text(encoding='utf8'))==obj,path
    else:original_write_json(path,obj)
def write_jsonl(path,rows):
    if Path(path).exists():assert read_jsonl(path)==rows,path
    else:original_write_jsonl(path,rows)
data=L/'data-v1';"""),
 ("write_json(D/'data-audit.json',result)","write_json(D/'data-audit-v2.json',result)")])
edit(D/'portable-check.py',[
 ("from counter_io import read_jsonl,write_jsonl,write_json,canonical,input_hash","from counter_io import read_jsonl,write_jsonl,write_json,canonical,input_hash\nfrom scripted_controls import policies"),
 ("--out score-new.json\n", "--out score-new.json\n\n默认请求U/128；审计其他条件须显式加 --mode S --thinking-budget 16 --max-new-tokens 128。\n调用方的条件与响应声明不同时，该行失败；不从响应反推请求条件。\n"),
 ("'two-counter-score-v1'","'two-counter-score-v2'"),
 ("'portable/two-counter-score-v1.zip';package.parent.mkdir(exist_ok=False)","'portable/two-counter-score-v2.zip';package.parent.mkdir(exist_ok=True)"),
 ("'controls-v1'","'controls-v2'"),
 ("    score_name=label+'.score.json'", "    requested=policies()[label];flags=['--mode',requested['mode'],'--max-new-tokens',str(requested['max_new_tokens'])]\n    if requested['thinking_budget'] is not None:flags+=['--thinking-budget',str(requested['thinking_budget'])]\n    score_name=label+'.score.json'"),
 ("'--out',score_name],", "'--out',score_name,*flags],"),
 ("'--out',label+'.renamed.score.json'],", "'--out',label+'.renamed.score.json',*flags],"),
 ("# Neither the dataset generator", """forged=read_jsonl(L/'controls-v2/S-16.responses.jsonl')
for row in forged:row['policy']=policies()['U']
write_jsonl(outside/'forged.responses.jsonl',forged)
run(['score_cli.py','--inputs','inputs.jsonl','--responses','forged.responses.jsonl','--out','forged.score.json','--mode','S','--thinking-budget','16','--max-new-tokens','128'],outside/'forged.log')
rejected=json.loads((outside/'forged.score.json').read_text(encoding='utf8'))
assert rejected['successes']==0 and all(r['error']=='requested policy mismatch' for r in rejected['details'])
# Neither the dataset generator"""),
 ("'score_runs':len(results)*2,", "'positive_score_runs':len(results)*2,'policy_forgery_rejected_rows':len(tasks),'score_runs':len(results)*2+1,"),
 ("D/'portable-check.json'", "D/'portable-check-v2.json'"),
 ("L/'portable/manifest.json'", "L/'portable/manifest-v2.json'")])
edit(D/'review-controls.py',[
 ("from independent_score import score", "from independent_score import score\nfrom scripted_controls import policies"),
 ("'controls-v1'", "'controls-v2'"),
 ("result=score(tasks,responses);", "assert r['policy']==policies()[label]\n    result=score(tasks,responses,policies()[label]);"),
 ("'fixtures-v1/cases.json'", "'fixtures-v2/cases.json'"),
 ("D/'controls-review.json'", "D/'controls-review-v2.json'"),
 ("raw summaries count True flags only, individual audits retain null.", "both summaries and individual audits retain null in current v2.")])
print('Caller-policy binding propagated to tests, audit, CLI and portable verification')
