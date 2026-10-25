"""One fresh-process inference measurement; process memory includes imports and buffers."""
from pathlib import Path
import argparse,json,os,time
from reservation_backend_queue import run_backend_queue
from reservation_memory import memory_counters
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--backend',choices=['base','fusion','ptq-base','ptq-fusion'],required=True)
    for name in ['model','inputs','out']:p.add_argument('--'+name,required=True)
    p.add_argument('--candidates');p.add_argument('--batch-size',type=int,default=4);p.add_argument('--threads',type=int,default=2);a=p.parse_args()
    out=Path(a.out);out.mkdir(parents=True,exist_ok=False);before=memory_counters();started=time.perf_counter()
    report=run_backend_queue(a.backend,a.model,a.inputs,out/'queue',a.candidates,a.batch_size,127,a.threads)
    measurement={'backend':a.backend,'worker_pid':os.getpid(),'before_model_load':before,'after_inference':memory_counters(),
                 'driver_seconds_after_imports':time.perf_counter()-started,'queue':report,
                 'scope':'fresh process, warm/cold OS file cache not controlled; whole-process peak includes imports and buffers; FP32 execution for every backend'}
    (out/'measurement.json').write_text(json.dumps(measurement,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n');print(json.dumps(measurement))
