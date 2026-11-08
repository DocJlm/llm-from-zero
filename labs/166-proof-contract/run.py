"""Compile the original examples, replay their declarations, and compare the required theorem."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
VERIFIER_SHA = '9ede32477aacf1b533d14844517ddaa8ea65da45833b79fe70465ed9401b1761'
# Expected messages distinguish a mathematical rejection from a missing installation.
SCENARIOS = [
    ('Requirement','Correct',False,'accepted','Finished with no errors.'),
    ('Requirement','Helper',False,'accepted','Finished with no errors.'),
    ('Requirement','Requirement',False,'rejected','sorryAx'),
    ('Requirement','Assumed',False,'rejected','trustMe'),
    ('Requirement','ChangedGoal',False,'rejected','does not have the same type'),
    ('Requirement','Renamed',False,'rejected','not found in submission'),
    ('Requirement','ChangedBody',False,'rejected','does not match the requirement'),
    ('Requirement','Invalid',False,'compile_error','Type mismatch'),
    ('FalseRequirement','Counterexample',False,'rejected','does not have the same type'),
    ('FalseRequirement','Counterexample',True,'accepted','Finished with no errors.'),
]


def execute(command, cwd, env, timeout):
    proc = subprocess.run(command, cwd=cwd, env=env, stdin=subprocess.DEVNULL,
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=timeout)
    return proc.returncode, proc.stdout.decode('utf8',errors='replace')


def portable_log(text, paths):
    flags = re.IGNORECASE if os.name == 'nt' else 0
    for path, label in paths:
        for spelling in (str(path), path.as_posix()):
            text = re.sub(re.escape(spelling), label, text, flags=flags)
    return text


def run(lean, verifier, out, timeout):
    if sha256(verifier.read_bytes()).hexdigest() != VERIFIER_SHA:
        raise ValueError('Use Main.lean from the revision and SHA-256 listed in SOURCES.md.')
    env = os.environ.copy()
    env.pop('LEAN_PATH',None)
    code, version = execute([lean,'--version'], HERE, env, timeout)
    if code or not re.search(r'version 4\.29\.1[, )]', version):
        raise RuntimeError('This exercise uses Lean 4.29.1: '+version)
    if out.exists():
        raise FileExistsError(f'Choose a new output directory: {out}')
    out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='ticket-proof-') as work:
        work = Path(work)
        paths = [(work,'[work]'),(verifier,'[Main.lean]'),(Path(lean).parent.parent,'[lean]')]
        compiled, outputs = {}, {}
        for src in sorted((HERE/'examples').glob('*.lean')):
            folder = work/src.stem
            objects = folder/'.lake/build/lib/lean'
            objects.mkdir(parents=True)
            shutil.copyfile(src,folder/'Exercise.lean')
            obj = objects/'Exercise.olean'
            rc,log = execute([lean,'-o',str(obj),'Exercise.lean'],folder,env,timeout)
            print(f'Compiled {src.stem}: exit {rc}', flush=True)
            compiled[src.stem] = {'exit':rc, 'sha256':sha256(src.read_bytes()).hexdigest(),
                                  'placeholder_warning':'uses `sorry`' in log}
            outputs[src.stem]=(obj,log)
            if (rc==0) != obj.is_file():
                raise RuntimeError('Unexpected compiler output for '+src.stem)
        results, logs = [], {}
        for number,(target,candidate,negation,expect,marker) in enumerate(SCENARIOS,1):
            target_obj, target_log = outputs[target]
            if compiled[target]['exit'] != 0:
                raise RuntimeError(target_log)
            candidate_obj, log = outputs[candidate]
            verify_exit = None
            if compiled[candidate]['exit']:
                verdict='compile_error'
            else:
                args = ['--allow-negation'] if negation else []
                verify_exit, log = execute([lean,'--run',str(verifier),*args,str(target_obj),str(candidate_obj)],work,env,timeout)
                verdict='accepted' if verify_exit==0 else 'rejected'
            if verdict!=expect or marker.casefold() not in log.casefold():
                raise RuntimeError(f'{target}/{candidate}, negation={negation}: {verdict}\n{log}')
            print(f'Checked {candidate}, allow_negation={negation}: {verdict}',flush=True)
            logs[f'{number:02d}-{candidate}.txt']=portable_log(log,paths)
            results.append({'target':target,'candidate':candidate,'allow_negation':negation,
                            'compile_exit':compiled[candidate]['exit'],'verifier_exit':verify_exit,
                            'verdict':verdict,'confirmed_output_fragment':marker})
        record={'lean':version.strip(),'verifier_sha256':VERIFIER_SHA,'compiled':compiled,'results':results}
        with tempfile.TemporaryDirectory(dir=out.parent,prefix='proof-output-') as staging:
            ready=Path(staging)/'result'
            (ready/'logs').mkdir(parents=True)
            for file,data in logs.items():
                (ready/'logs'/file).write_bytes(data.encode())
            for name,(_,log) in outputs.items():
                (ready/'logs'/('compile-'+name+'.txt')).write_bytes(portable_log(log,paths).encode())
            (ready/'result.json').write_bytes((json.dumps(record,ensure_ascii=False,indent=2)+'\n').encode())
            ready.rename(out)
    return results


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--lean',default='lean',help='Lean 4.29.1 executable')
    parser.add_argument('--verifier',type=Path,required=True,help='Pinned LeanstralSafeVerify Main.lean')
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--timeout-seconds',type=int,help='Optional wall-clock limit for each compiler or verifier call')
    args=parser.parse_args()
    if args.timeout_seconds is not None and args.timeout_seconds <= 0:
        parser.error('--timeout-seconds must be positive')
    binary=shutil.which(args.lean)
    if binary is None:
        parser.error('Lean executable could not be found.')
    run(str(Path(binary).resolve()),args.verifier.resolve(),args.out.resolve(),args.timeout_seconds)
