"""Check Lab120 file names, internal consistency, and a separately saved manifest hash."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import runpy
import sys

CORE=Path(__file__).resolve().with_name('record_packet_v1.py')
PIN='67d1bd89fedcc9d12901d93f7c0a2b94c262c02da0a8c0510fa7af8678f143cb'
REQUIRED=frozenset({
    'archived-evidence/normal-scenarios-v1.json',
    'archived-evidence/interpret_v1.py',
    'archived-evidence/report.json',
    'author-resources.json',
    'inspection.json',
    'record-spec.json',
    'record_packet_v1.py',
    'resource-summary.json'
})


def inspect(folder,prior):
    if not re.fullmatch('[0-9a-f]{64}',prior):
        raise ValueError('supply the saved 64-character lowercase SHA256')
    # Load the known companion verifier, never a program from the packet under inspection.
    if sha256(CORE.read_bytes()).hexdigest()!=PIN:
        raise ValueError('unexpected verifier identity')
    verifier=runpy.run_path(str(CORE))
    root=Path(folder).resolve(strict=True)
    path=verifier['safe_path'](root,'manifest.json')
    initial=sha256(path.read_bytes()).hexdigest()
    actual={p.relative_to(root).as_posix() for p in root.rglob('*') if p.is_file()}
    required=REQUIRED|{'manifest.json'}
    error=None
    try:
        result=verifier['verify_packet'](root)
        if result['manifest_sha256']!=initial:
            raise RuntimeError('manifest changed during verification')
    except (ValueError,OSError,KeyError,TypeError,AttributeError) as exc:
        error=str(exc)
    if sha256(path.read_bytes()).hexdigest()!=initial:
        raise RuntimeError('manifest changed during verification')
    return dict(manifest_sha256=initial,manifest_matches_saved=initial==prior,
                internal_consistency=error is None,verification_error=error,
                exact_file_set=actual==required,missing=sorted(required-actual),extra=sorted(actual-required),
                accepted=actual==required and error is None and initial==prior,
                scope='Lab120 stable local copies only; does not authenticate the supplied hash or validate scientific claims')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--packet',type=Path,required=True)
    parser.add_argument('--expected-manifest-sha256',required=True)
    args=parser.parse_args()
    try:
        result=inspect(args.packet,args.expected_manifest_sha256)
    except (OSError,ValueError,RuntimeError) as exc:
        print(str(exc),file=sys.stderr)
        return 2
    print(json.dumps(result,indent=2))
    return 0 if result['accepted'] else 1


if __name__=='__main__':
    raise SystemExit(main())
