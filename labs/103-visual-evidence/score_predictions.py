"""Merge explicit shards and score against the complete frozen registry."""
from pathlib import Path
import argparse
import json
import platform
import sys

from evidence_eval import (ContractError, fresh_output, identity, load_materials,
    strict_json, score_packages, write_json)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--predictions', nargs='+', required=True)
    parser.add_argument('--output', required=True)
    args = parser.parse_args()
    try:
        materials = load_materials()
        paths = [Path(p).resolve() for p in args.predictions]
        source_bytes = [p.read_bytes() for p in paths]
        packages = [strict_json(data.decode('utf-8')) for data in source_bytes]
        report = score_packages(packages, materials)
        output = fresh_output(args.output)
        for i,data in enumerate(source_bytes):
            (output/('predictions-'+str(i)+'.json')).write_bytes(data)
        write_json(output/'scores.json', report)
        manifest = dict(status='finite_answer_scoring_completed',kind=report['header']['kind'],python=platform.python_version(),sources=[identity(Path(__file__)),identity(Path(__file__).with_name('evidence_eval.py'))],outputs=[identity(p) for p in sorted(output.iterdir()) if p.is_file()],provenance_note='The caller supplies kind and execution claims. Scoring does not authenticate an external model run.')
        write_json(output/'manifest.json', manifest)
        print(json.dumps(dict(kind=manifest['kind'],rows=report['summary']['rows'],groups=report['summary']['groups'],edges=report['summary']['edges']),ensure_ascii=False))
    except (ContractError,OSError,UnicodeError) as exc:
        print(str(exc),file=sys.stderr)
        return 2
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
