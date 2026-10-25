"""Record the actual interpreter PID, not a Windows virtualenv redirector PID."""
import os,runpy,sys,traceback
from pathlib import Path
from doorway_world.io import read_json,write_json
from .common import process_identity

def main(attempt):
    p=Path(attempt);request=read_json(p/'invocation.json');args=request['target_arguments']
    write_json(p/'process.json',process_identity(os.getpid()))
    code=0
    try:
        if args[0]=='-c':
            sys.argv=['-c',*args[2:]];exec(compile(args[1],'<stage-command>','exec'),{'__name__':'__main__'})
        else:
            sys.argv=list(args);runpy.run_path(args[0],run_name='__main__')
    except SystemExit as exc:
        code=exc.code if isinstance(exc.code,int) else (0 if exc.code is None else 1)
        if not isinstance(exc.code,(int,type(None))):print(exc.code,file=sys.stderr)
    except BaseException:
        traceback.print_exc();code=1
    write_json(p/'terminal.json',{'exit_code':code,'writer':'actual worker interpreter'})
    return code
if __name__=='__main__':sys.exit(main(sys.argv[1]))
