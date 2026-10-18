"""Start the local evidence reading application; no public listener or model download."""
from pathlib import Path
import argparse,json,signal,sys,threading
from .web_service_v1 import WebService

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--workspace',required=True);p.add_argument('--initialize',action='store_true');p.add_argument('--port',type=int,default=0)
    p.add_argument('--connection-file',required=True);p.add_argument('--stop-file');p.add_argument('--qwen-model-dir');p.add_argument('--qwen-python',default=sys.executable)
    p.add_argument('--whisper-source-dir');p.add_argument('--whisper-weights');p.add_argument('--asr-python',default=sys.executable);a=p.parse_args()
    connection=Path(a.connection_file).resolve()
    if connection.exists():raise RuntimeError('Use a new private connection file for this server session')
    config={}
    if a.qwen_model_dir:config['qwen']={'python':str(Path(a.qwen_python).resolve()),'model_dir':str(Path(a.qwen_model_dir).resolve())}
    if a.whisper_source_dir and a.whisper_weights:config['asr']={'python':str(Path(a.asr_python).resolve()),'source_dir':str(Path(a.whisper_source_dir).resolve()),'weights':str(Path(a.whisper_weights).resolve())}
    stop=threading.Event();signal.signal(signal.SIGINT,lambda *_:stop.set());signal.signal(signal.SIGTERM,lambda *_:stop.set())
    service=WebService(a.workspace,port=a.port,initialize=a.initialize,configuration=config)
    try:
        service.start();connection.parent.mkdir(parents=True,exist_ok=True)
        with connection.open('x',encoding='utf-8') as f:json.dump({'origin':service.origin,'capability':service.capability},f)
        print(json.dumps({'origin':service.origin,'connection_file':str(connection),'workspace':str(Path(a.workspace).resolve()),'status':'running'}),flush=True)
        while not stop.wait(.5):
            if a.stop_file and Path(a.stop_file).exists():break
    finally:service.close()

if __name__=='__main__':main()
