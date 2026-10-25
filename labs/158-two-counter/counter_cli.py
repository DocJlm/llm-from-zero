"""Runnable data, arithmetic baseline and explicitly scripted budget demonstrations."""
import argparse
from pathlib import Path
from counter_io import read_jsonl,write_json,write_jsonl,encode_input,TOKENS,policy
from generate_data import build,reference,trace_ids,answer_ids
from budget_controller import run_producer
from scripted_controls import oracle_producer,policies
from independent_score import score

def run_reference(inputs,out):
    out=Path(out);out.mkdir(exist_ok=False);tasks=read_jsonl(inputs)
    responses=[run_producer(t,policy('U'),oracle_producer(t,'direct'),'analytic_reference') for t in tasks]
    write_jsonl(out/'responses.jsonl',responses)
    result=score(tasks,responses);write_json(out/'score.json',result)
    return {k:v for k,v in result.items() if k!='details'}

def run_controls(inputs,out):
    out=Path(out);out.mkdir(exist_ok=False);tasks=read_jsonl(inputs);summary={}
    for label,p in policies().items():
        responses=[run_producer(t,p,oracle_producer(t),'scripted_fixture') for t in tasks]
        write_jsonl(out/(label+'.responses.jsonl'),responses)
        result=score(tasks,responses,p);write_json(out/(label+'.score.json'),result)
        audits=[r['audit'] for r in result['details']]
        summary[label]={'policy':p,'successes':result['successes'],'denominator':result['denominator'],'generated_tokens':result['known_generated_tokens'],
          'forced_tokens':sum(a['counts']['forced_tokens'] for a in audits),'prefill_tokens':sum(a['counts']['prefill_tokens'] for a in audits),
          'thinking_tokens':sum(a['counts']['thinking_tokens'] for a in audits),'over_thinking_budget':sum(a['thinking_budget_exceeded'] is True for a in audits) if p['thinking_budget'] is not None else None,
          'trace_fragments':sum(a['trace_fragment'] for a in audits),'prompt_tokens':sum(len(encode_input(t,p)) for t in tasks),
          'stop_reasons':{reason:sum(r['stop_reason']==reason for r in responses) for reason in sorted({r['stop_reason'] for r in responses})}}
    write_json(out/'summary.json',{'source_kind':'scripted_fixture','neural_calls':0,'purpose':'Counter/transition demonstration with an arithmetic oracle; not model ability or budget gains.','conditions':summary})
    return summary

if __name__=='__main__':
    p=argparse.ArgumentParser();sub=p.add_subparsers(dest='cmd',required=True)
    d=sub.add_parser('data');d.add_argument('--seed',type=int,default=17);d.add_argument('--out',required=True)
    for name in ['reference','controls']:
        c=sub.add_parser(name);c.add_argument('--inputs',required=True);c.add_argument('--out',required=True)
    a=p.parse_args()
    if a.cmd=='data':result=build(a.out,a.seed)
    elif a.cmd=='reference':result=run_reference(a.inputs,a.out)
    else:result=run_controls(a.inputs,a.out)
    print(result)
