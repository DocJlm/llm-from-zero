"""Create a new deterministic CPU result directory. Standard library only."""
import argparse
import platform
import sys
from pathlib import Path
from common import ROOT, SOURCE_FILES, OUTPUT_FILES, read, save, save_rows, identity, require
from corpus import generate
from oracle import interpret
from rules import predictions, summarize
from mechanisms import checks

def run(out):
    require(__debug__, 'optimized Python (-O) is not a supported invocation')
    sources = {name:identity(ROOT/name) for name in SOURCE_FILES}
    config=read(ROOT/'config.json')
    # mkdir intentionally refuses an existing directory, including a partial run.
    out.mkdir(parents=True,exist_ok=False)
    problems,worlds,generation=generate(config)
    answers=[{'id':p['id'],**interpret(p['tokens'])} for p in problems]
    predicted=predictions(problems)
    for name,data in [('problems.jsonl',problems),('worlds.jsonl',worlds),('answers.jsonl',answers),('predictions.jsonl',predicted)]:
        save_rows(out/name,data)
    save(out/'generation.json',generation)
    save(out/'scores.json',summarize(problems,answers,predicted))
    save(out/'mechanisms.json',checks())
    save(out/'manifest.json',{'schema':'label-window-run-v1','sources':sources,
        'outputs':{name:identity(out/name) for name in OUTPUT_FILES},
        'environment':{'python':platform.python_version(),'implementation':platform.python_implementation(),'device':'cpu'},
        'scope':{'neural_model_calls':0,'training_steps':0,'GPU_calls':0,'network_calls':0}})
    print('Created',out,'worlds',len(worlds),'examples',len(problems),'rule predictions',len(predicted))

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--out',type=Path,required=True)
    try:run(parser.parse_args().out)
    except (ValueError,OSError) as e:print('REJECTED:',e,file=sys.stderr);sys.exit(1)
