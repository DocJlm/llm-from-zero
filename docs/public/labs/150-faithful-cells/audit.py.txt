"""Actual file-open audit for the selected data root, not a general sandbox."""
from pathlib import Path
import sys
from common import require

def enable(root,role):
    require(role in ['train','generate','score'],'role');root=Path(root).resolve();events=[]
    allowed={'manifest.json'}
    if role=='train':allowed|={'public/train.jsonl','public/validation.jsonl','private/train.jsonl','private/validation.jsonl'}
    elif role=='generate':allowed|={'public/test.jsonl'}
    else:allowed|={'public/test.jsonl','private/test.jsonl'}
    def hook(event,args):
        if event!='open' or not isinstance(args[0],(str,bytes,Path)):return
        path=Path(args[0]).resolve()
        if not path.is_relative_to(root):return
        name=path.relative_to(root).as_posix();mode=args[1];flags=args[2]
        ok=name in allowed or (name.startswith('public/images/') and name.endswith('.png'))
        write=bool(flags & (1|2|64|512|1024)) if type(flags) is int else False
        ok=ok and not write;events.append({'path':name,'allowed':ok,'role':role,'write':write})
        if not ok:raise PermissionError('Data role rejected '+name)
    sys.addaudithook(hook);return events
