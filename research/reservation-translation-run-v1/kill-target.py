from pathlib import Path
import json,os,runpy,sys

marker=Path(sys.argv[1]);queue_script=Path(sys.argv[2]);args=sys.argv[3:]
marker.write_text(json.dumps({'worker_pid':os.getpid(),'parent_pid':os.getppid(),'executable':sys.executable},indent=2)+'\n',encoding='utf8',newline='\n')
sys.path.insert(0,str(queue_script.parent));sys.argv=[str(queue_script),*args];runpy.run_path(str(queue_script),run_name='__main__')
