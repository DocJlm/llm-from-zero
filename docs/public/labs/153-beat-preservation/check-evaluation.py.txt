"""Damage actual sampled output bundles without allowing them to pick a denominator."""
from pathlib import Path
import argparse,shutil,json
from protocol import *
from evaluate import evaluate

def check(data,runs,output):
    out=new_dir(output);runs=Path(runs);cases=[]
    def fixture(name):
        folder=out/name;folder.mkdir()
        for family in ('G','E'):
            src=runs/('timed-'+family+'-v2');dst=folder/family;dst.mkdir();entries=jsonl_read((src/'outputs.jsonl').read_bytes())
            for n in ['outputs.jsonl','requested-ids.json','summary.json']:(dst/n).write_bytes((src/n).read_bytes())
            for entry in entries:
                for key in ('wav','raw'):
                    target=dst/entry[key];target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(src/entry[key],target)
        return folder
    def run(name,modify,expected_protocol):
        folder=fixture(name);modify(folder);report=evaluate(data,folder/'G',folder/'E',folder/'score',arm='timed');n=report['overall']['requested'];passed=report['overall']['successes']['protocol']
        assert n==32 and passed==expected_protocol,(name,n,passed);cases.append({'name':name,'denominator':n,'protocol_successes':passed,'expected':expected_protocol,'passed':True})
    def change_ids(folder):
        p=folder/'E/requested-ids.json';ids=parse_json(p.read_bytes());p.write_bytes(canonical(ids[:-1]))
    def missing_wave(folder):
        entry=jsonl_read((folder/'E/outputs.jsonl').read_bytes())[0];(folder/'E'/entry['wav']).unlink()
    def corrupt_wave(folder):
        entry=jsonl_read((folder/'E/outputs.jsonl').read_bytes())[0];(folder/'E'/entry['wav']).write_bytes(b'corrupt real WAV')
    def duplicate(folder):
        p=folder/'E/outputs.jsonl';rows=jsonl_read(p.read_bytes());p.write_bytes(jsonl_bytes(rows+[rows[0]]))
    def out_of_scope(folder):
        p=folder/'E/outputs.jsonl';rows=jsonl_read(p.read_bytes());rows[0]['request_id']=0;p.write_bytes(jsonl_bytes(rows))
    def missing_summary(folder):(folder/'G/summary.json').unlink()
    def model_mismatch(folder):
        p=folder/'E/summary.json';s=parse_json(p.read_bytes());s['model_sha256']='0'*64;p.write_bytes(canonical(s))
    run('unchanged-actual-files',lambda p:None,32)
    run('shrunk-self-declared-IDs',change_ids,4)
    run('missing-one-WAV',missing_wave,31)
    run('corrupt-one-WAV',corrupt_wave,31)
    run('duplicate-output-ID',duplicate,31)
    run('missing-entire-E-index',lambda p:(p/'E/outputs.jsonl').unlink(),4)
    run('invalid-E-index',lambda p:(p/'E/outputs.jsonl').write_bytes(b'{broken'),4)
    run('out-of-scope-ID',out_of_scope,4)
    run('missing-G-summary',missing_summary,28)
    run('mismatched-G-E-model',model_mismatch,0)
    run('array-instead-of-summary',lambda p:(p/'E/summary.json').write_bytes(b'[]'),4)
    run('null-instead-of-summary',lambda p:(p/'E/summary.json').write_bytes(b'null'),4)
    def float_ids(folder):
        p=folder/'E/requested-ids.json';p.write_bytes(canonical([float(i) for i in parse_json(p.read_bytes())]))
    run('float-request-IDs',float_ids,4)
    report={'passed':True,'cases':cases,'neural_calls':0,'copied_from_actual_model_outputs':True,'new_model_generation':False,'fixed_request_denominator':32};write_json(out/'results.json',report);print(json.dumps({'passed':True,'cases':len(cases),'all_denominators':32}))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--data',required=True);p.add_argument('--runs',required=True);p.add_argument('--output',required=True);a=p.parse_args();check(a.data,a.runs,a.output)
