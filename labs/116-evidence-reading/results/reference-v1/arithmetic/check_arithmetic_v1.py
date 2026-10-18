"""Arithmetic on transcribed report values and authored counterexamples, not evidence adjudication."""
from pathlib import Path
from fractions import Fraction
import argparse,hashlib,json

def rate_comparison(baseline,method):
    a,b=Fraction(baseline),Fraction(method)
    if a<=0 or b<=0:raise ValueError('rates_must_be_positive')
    return {'method_over_baseline':str(b/a),'throughput_relative_increase':str((b-a)/a),'fixed_work_time_relative_reduction':str(1-a/b),'throughput_increase_percent_approx':round(float((b-a)/a)*100,6),'fixed_work_time_reduction_percent_approx':round(float(1-a/b)*100,6)}

def formula_comparison(p,sum_sigma_squared):
    if type(p) is not int or p<=0:raise ValueError('p_must_be_positive_integer')
    total=Fraction(sum_sigma_squared)
    if not 0<=total<=p:raise ValueError('sum_outside_orthonormal_basis_bound')
    distance2=p-total;definition=total/p;derived=1-distance2/p;printed=(1-distance2)/p
    return {'p':p,'sum_sigma_squared':str(total),'distance_squared':str(distance2),'from_definition':str(definition),'derived_expression':str(derived),'printed_expression':str(printed),'printed_matches_definition_for_this_case':printed==definition}

def compute(data):
    if data.get('schema')!='lab116.numeric-inputs.v1':raise ValueError('unsupported_schema')
    t=data['throughput'];table=data['table5'];a=table['first']['scores'];b=table['second']['scores']
    if set(a)!=set(b):raise ValueError('metric_columns_differ')
    return {'scope':'arithmetic_only_not_source_verification_or_model_evaluation','upstream_model_execution':False,'rates':rate_comparison(t['baseline'],t['method']),'table5_second_minus_first_percentage_points':{key:str(Fraction(b[key])-Fraction(a[key])) for key in a},'formula_cases':[{'name':c['name'],**formula_comparison(c['p'],c['sum_sigma_squared'])} for c in data['formula_cases']],'semantic_judgments':'manual; see separately authored reference judgments','actual_model_results':None}

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--input',type=Path,required=True);parser.add_argument('--output',type=Path,required=True);args=parser.parse_args()
    raw=args.input.read_bytes();report=compute(json.loads(raw.decode('utf-8')));args.output.mkdir(parents=True,exist_ok=False)
    (args.output/'input.json').write_bytes(raw);(args.output/'check_arithmetic_v1.py').write_bytes(Path(__file__).read_bytes());report['input_sha256']=hashlib.sha256(raw).hexdigest()
    (args.output/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');print(json.dumps(report,ensure_ascii=False,indent=2))

if __name__=='__main__':main()
