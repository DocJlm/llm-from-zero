"""Save sanitized RGB transports and verify all request roundtrips, without a model."""
from pathlib import Path
import argparse
import json
import platform
import sys

import PIL

from evidence_eval import (ContractError, MATERIAL_SHA, PROTOCOL_SHA, fresh_output,
    identity, load_materials, load_prepared_payload, payload_digest, project_request,
    rgb_descriptor, sha, write_json)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True)
    args = parser.parse_args()
    try:
        materials = load_materials()
        output = fresh_output(args.output)
        images_dir = output/'image-payloads'
        images_dir.mkdir()
        receipts = []
        for row, expected in zip(materials['rows'], materials['registry'], strict=True):
            payload = project_request({k:row[k] for k in ('question','image_order')}, materials['assets'], materials['root'])
            if payload_digest(payload) != expected['request_sha256']:
                raise ContractError('projected content differs from registry')
            occurrences = []
            for im in payload['images']:
                descriptor = rgb_descriptor(im)
                path = images_dir/(descriptor['rgb_sha256']+'.png')
                if not path.exists():
                    im.save(path, format='PNG')
                occurrences.append(dict(file=path.relative_to(output).as_posix(),file_sha256=sha(path.read_bytes()),rgb_sha256=descriptor['rgb_sha256']))
            receipt = dict(**expected,text=payload['text'],image_occurrences=occurrences)
            restored = load_prepared_payload(receipt, output, expected['request_sha256'])
            if payload_digest(restored) != expected['request_sha256'] or any(im.info or getattr(im,'filename','') for im in restored['images']):
                raise ContractError('transport roundtrip leaked metadata or changed request')
            receipts.append(receipt)
        with (output/'requests.jsonl').open('x',encoding='utf-8',newline='\n') as stream:
            for receipt in receipts:
                stream.write(json.dumps(receipt,ensure_ascii=False,allow_nan=False)+'\n')
        report = dict(status='90_request_transport_roundtrips_checked_no_processor_or_model',material_sha256=MATERIAL_SHA,protocol_sha256=PROTOCOL_SHA,registry_sha256=materials['registry_sha256'],python=platform.python_version(),pillow=PIL.__version__,requests=len(receipts),text_only=sum(not r['image_occurrences'] for r in receipts),image_occurrences=sum(len(r['image_occurrences']) for r in receipts),stored_pixel_unique_images=len(list(images_dir.glob('*.png'))),sources=[identity(Path(__file__)),identity(Path(__file__).with_name('evidence_eval.py'))],outputs=[identity(p) for p in sorted(output.rglob('*')) if p.is_file()])
        write_json(output/'report.json', report)
        print(json.dumps({k:report[k] for k in ('status','requests','text_only','image_occurrences','stored_pixel_unique_images')}))
    except (ContractError,OSError) as exc:
        print(str(exc),file=sys.stderr)
        return 2
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
