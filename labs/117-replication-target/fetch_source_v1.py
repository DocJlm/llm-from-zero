"""Fetch the two public, pinned source artifacts; never execute downloaded code."""
from pathlib import Path
import argparse,hashlib,json,traceback,urllib.request

BASE='https://raw.githubusercontent.com/microsoft/LoRA/c4593f060e6a368d7bb5af5273b8e42810cdef90/'
FILES=[
    ('loralib/layers.py','layers.py','ea9fa6bd0930dfbf5af08440f6c71aeab3408cf07d3cca7620c86c45ea730797'),
    ('LICENSE.md','LICENSE.md','c2cfccb812fe482101a8f04597dfc5a9991a6b2748266c47ac91b6a5aae15383'),
]
def main():
    parser=argparse.ArgumentParser();parser.add_argument('--output-dir',type=Path,required=True);args=parser.parse_args()
    args.output_dir.mkdir(parents=True,exist_ok=False)
    records=[]
    try:
        for remote,name,expected in FILES:
            url=BASE+remote
            request=urllib.request.Request(url,headers={'User-Agent':'llm-from-zero-lab117/1'})
            with urllib.request.urlopen(request,timeout=30) as response:
                if response.status!=200:raise RuntimeError('source_http_status_'+str(response.status))
                raw=response.read()
            actual=hashlib.sha256(raw).hexdigest()
            if actual!=expected:raise ValueError('source_sha_mismatch_'+name)
            with (args.output_dir/name).open('xb') as f:f.write(raw)
            records.append({'url':url,'file':name,'bytes':len(raw),'sha256':actual})
        (args.output_dir/'sources.json').write_text(json.dumps(records,indent=2)+'\n',encoding='utf-8')
        print(json.dumps({'files':records,'executed_downloaded_code':False}))
    except Exception:
        (args.output_dir/'failure.txt').write_text(traceback.format_exc(),encoding='utf-8')
        raise
if __name__=='__main__':main()
