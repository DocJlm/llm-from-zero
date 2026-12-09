"""Build the five Lab120 examples in a new local folder. Never modify an existing packet."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import runpy

LAB=Path(__file__).resolve().parent
CASES=('unaltered','content_only','content_and_updated_hash','omitted_file_and_entry','substitute_name')


def exercise(root):
    if root.exists():
        raise FileExistsError('choose a new output folder')
    check=runpy.run_path(str(LAB/'check_packet.py'))
    core=LAB/'record_packet_v1.py'
    if sha256(core.read_bytes()).hexdigest()!=check['PIN']:
        raise ValueError('unexpected verifier identity')
    build=runpy.run_path(str(core))['build_packet']
    root.mkdir(parents=True,exist_ok=False)
    base=root/CASES[0]
    first=build(LAB/'record-spec-v1.json',LAB/'author-resources-v1.json',base)
    saved=first['manifest_sha256']
    # The note lives beside the packets, outside the directory each manifest describes.
    (root/'first-sha256.txt').write_bytes((saved+'\n').encode('ascii'))
    for variant in CASES[1:]:
        dest=root/variant
        dest.mkdir()
        raw=(base/'manifest.json').read_bytes()
        manifest=json.loads(raw)
        kept=[]
        for row in manifest['files']:
            name=row['path']
            data=(base/name).read_bytes()
            if name=='resource-summary.json':
                if variant=='omitted_file_and_entry':
                    continue
                if variant=='substitute_name':
                    row['path']='another-summary.json'
            if name=='inspection.json' and variant in ('content_only','content_and_updated_hash'):
                if not data.endswith(b'\n'):
                    raise ValueError('expected a newline in the authored report')
                data=data[:-1]+b' '
                if variant=='content_and_updated_hash':
                    row['sha256']=sha256(data).hexdigest()
            output=dest/row['path']
            output.parent.mkdir(parents=True,exist_ok=True)
            with output.open('xb') as stream:
                stream.write(data)
            kept.append(row)
        manifest['files']=kept
        if variant!='content_only':
            raw=(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n').encode()
        (dest/'manifest.json').write_bytes(raw)
    return dict(saved=saved,results={key:check['inspect'](root/key,saved) for key in CASES})


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    print(json.dumps(exercise(args.output),indent=2,ensure_ascii=True))
