"""Test-only crash/lock actor. Production request schemas cannot trigger these hooks."""
from contextlib import contextmanager
from pathlib import Path
import argparse,json,os
from legacy_bridge_v1 import Runtime,AppError
from workspace_v1 import Workspace

p=argparse.ArgumentParser();p.add_argument('--workspace',required=True);p.add_argument('--phase',required=True,choices=['before_commit','after_commit','legacy_writer','legacy_reader']);p.add_argument('--request');args=p.parse_args()
if args.phase in ['legacy_writer','legacy_reader']:
    try:
        with Runtime(args.workspace,writable=args.phase=='legacy_writer') as app:result={'opened':True,'tasks':[t['task_id'] for t in app.tasks()['items']]}
    except AppError as e:result={'opened':False,'code':e.code}
    print(json.dumps(result));raise SystemExit(0)
request=json.loads(Path(args.request).read_text(encoding='utf-8'))
with Workspace(args.workspace,writable=True) as app:
    real=app.store.transaction
    @contextmanager
    def injected():
        with real() as con:
            yield con
            if args.phase=='before_commit':os._exit(73)
        if args.phase=='after_commit':os._exit(74)
    app.store.transaction=injected
    app.save_note(**request)
raise SystemExit('fault hook did not execute')
